import json
import os
from collections import defaultdict
from datetime import datetime

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

file_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\candidates.jsonl"

def parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except Exception:
        return None

def main():
    company_dates = defaultdict(list)
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            for job in cand.get("career_history", []):
                comp = job.get("company")
                start_str = job.get("start_date")
                if comp and start_str:
                    dt = parse_date(start_str)
                    if dt:
                        company_dates[comp].append(dt)
                        
    # For each company, sort dates
    company_earliest = {}
    for comp, dates in company_dates.items():
        dates.sort()
        company_earliest[comp] = dates
        
    print("Listing all companies and their earliest start dates:")
    # We want to identify companies that are "founded 3 years ago" (founded in 2023 or later, i.e., in 2026, their earliest employee started in 2023)
    # But wait, if a honeypot candidate has a start date of 2015, then the absolute earliest start date in the dataset
    # would be 2015!
    # So we need to look at the second-earliest or 5th-earliest start date to see if the company is actually a startup.
    # If the 5th percentile of start dates is after 2022-12-31, then it's a recent startup!
    # Let's check how many companies fit this.
    
    startups = []
    for comp, dates in company_earliest.items():
        n = len(dates)
        # 5th percentile index
        p5_idx = max(0, int(n * 0.05))
        p5_date = dates[p5_idx]
        abs_min = dates[0]
        
        print(f"  Company: {comp:25s} | Count: {n:5d} | Abs Min: {abs_min.strftime('%Y-%m-%d')} | P5: {p5_date.strftime('%Y-%m-%d')}")
        
        # If P5 date is in 2023 or later, it's a startup founded 3 years ago
        if p5_date >= datetime(2023, 1, 1):
            startups.append((comp, abs_min, p5_date))
            
    print(f"\nPotential startups founded recently (P5 start date >= 2023):")
    for comp, abs_min, p5_date in startups:
        print(f"  {comp:25s} | Abs Min: {abs_min.strftime('%Y-%m-%d')} | P5: {p5_date.strftime('%Y-%m-%d')}")
        
    # Let's find any candidate whose start date at these startup companies is before 2022
    startup_honeypots = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            for job in cand.get("career_history", []):
                comp = job.get("company")
                start_str = job.get("start_date")
                start_dt = parse_date(start_str)
                if comp and start_dt:
                    # Check if it's one of our startups and the candidate started before 2022
                    # (i.e. more than 1 year before the company's real launch)
                    is_startup = False
                    for s_comp, _, p5_d in startups:
                        if comp == s_comp:
                            is_startup = True
                            p5_limit = p5_d
                            break
                    if is_startup and start_dt < datetime(2022, 1, 1):
                        startup_honeypots.append({
                            "id": cand["candidate_id"],
                            "name": cand["profile"]["anonymized_name"],
                            "company": comp,
                            "start_date": start_str,
                            "p5_date": p5_limit.strftime("%Y-%m-%d")
                        })
                        
    print(f"\nFound {len(startup_honeypots)} candidates with startup-founding time anomalies.")
    for h in startup_honeypots[:10]:
        print(f"  ID: {h['id']} | Name: {h['name']} | Company: {h['company']} | Claimed Start: {h['start_date']} | Company Launch (P5): {h['p5_date']}")

if __name__ == "__main__":
    main()
