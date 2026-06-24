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
    print("Gathering company profiles...")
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
                        
    # Sort dates for each company and store the top elements
    company_start_sorted = {}
    for comp, dates in company_dates.items():
        dates.sort()
        company_start_sorted[comp] = dates
        
    print("Scanning candidates for strict anomalies...")
    
    honeypots = []
    
    count = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            count += 1
            cid = cand["candidate_id"]
            prof = cand.get("profile", {})
            history = cand.get("career_history", [])
            edu = cand.get("education", [])
            skills = cand.get("skills", [])
            
            reasons = []
            
            # 1. expert skills with 0 duration_months
            expert_0_months = 0
            for sk in skills:
                if sk.get("proficiency") in ["expert"] and sk.get("duration_months", 0) <= 0:
                    expert_0_months += 1
            if expert_0_months >= 8:
                reasons.append(f"Expert skills with 0 months: {expert_0_months}")
                
            # 2. Company founding check (O(1) logic)
            for job in history:
                comp = job.get("company")
                start_str = job.get("start_date")
                start_dt = parse_date(start_str)
                if comp and start_dt and comp in company_start_sorted:
                    all_dates = company_start_sorted[comp]
                    if len(all_dates) > 1:
                        # If this candidate is the earliest employee at the company
                        if start_dt == all_dates[0]:
                            # Compare with the 2nd earliest employee
                            earliest_other = all_dates[1]
                            gap_months = (earliest_other.year - start_dt.year) * 12 + (earliest_other.month - start_dt.month)
                            if gap_months >= 60 and earliest_other >= datetime(2023, 1, 1):
                                end_str = job.get("end_date")
                                end_dt = parse_date(end_str) if end_str else datetime(2026, 6, 24)
                                duration_yrs = (end_dt - start_dt).days / 365.25
                                if duration_yrs >= 5:
                                    reasons.append(f"Worked at {comp} for {duration_yrs:.1f} yrs starting {start_str}, but next employee started {earliest_other.strftime('%Y-%m-%d')} (gap of {gap_months} months)")

            # 3. Education Timeline check
            edu_start_years = [e.get("start_year") for e in edu if e.get("start_year") is not None]
            min_edu_start = min(edu_start_years) if edu_start_years else None
            
            earliest_job_year = None
            for job in history:
                start_str = job.get("start_date")
                start_dt = parse_date(start_str)
                if start_dt:
                    if earliest_job_year is None or start_dt.year < earliest_job_year:
                        earliest_job_year = start_dt.year
                        
            if min_edu_start and earliest_job_year:
                # If they started working 6+ years before they started college
                if min_edu_start - earliest_job_year >= 6:
                    reasons.append(f"Started working in {earliest_job_year} but started college in {min_edu_start} (gap of {min_edu_start - earliest_job_year} years)")
                    
            if reasons:
                honeypots.append({
                    "id": cid,
                    "reasons": reasons,
                    "name": prof.get("anonymized_name"),
                    "title": prof.get("current_title")
                })
                
    print(f"Total processed: {count}")
    print(f"Found {len(honeypots)} exact honeypots with strict rules.")
    
    with open("honeypots_strict.json", "w") as out_f:
        json.dump(honeypots, out_f, indent=2)
        
    for h in honeypots[:10]:
        print(f"\nID: {h['id']} | Name: {h['name']} | Title: {h['title']}")
        for r in h['reasons']:
            print(f"  Reason: {r}")

if __name__ == "__main__":
    main()
