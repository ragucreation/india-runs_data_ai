import json
import os
from collections import defaultdict, Counter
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

def scan_all():
    print("Scanning all 100,000 candidates for anomalies...")
    
    # Pass 1: Collect company start dates
    company_start_dates = defaultdict(list)
    count = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            count += 1
            for job in cand.get("career_history", []):
                company = job.get("company")
                start_str = job.get("start_date")
                if company and start_str:
                    company_start_dates[company].append(start_str)
                    
    # Compute the earliest start date for each company
    company_earliest_start = {}
    for comp, dates in company_start_dates.items():
        parsed_dates = [parse_date(d) for d in dates if parse_date(d)]
        if parsed_dates:
            company_earliest_start[comp] = min(parsed_dates)
            
    # Pass 2: Check each candidate for contradictions
    anomalies = []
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
            
            # 1. Expert/Advanced skills with 0 months
            expert_advanced_0_months = 0
            for sk in skills:
                if sk.get("proficiency") in ["expert", "advanced"] and sk.get("duration_months", 0) <= 0:
                    expert_advanced_0_months += 1
            if expert_advanced_0_months >= 1: # We lower it to 1 to see how many candidates have this
                reasons.append(f"Expert/Advanced skills with 0 months: {expert_advanced_0_months}")
                
            # 2. Company founding time contradiction
            # Let's check if the candidate worked for a duration longer than the company's existence
            for job in history:
                comp = job.get("company")
                start_str = job.get("start_date")
                end_str = job.get("end_date")
                
                start_dt = parse_date(start_str)
                end_dt = parse_date(end_str) if end_str else datetime(2026, 6, 24)
                
                if comp and comp in company_earliest_start:
                    # Let's count how many other candidates started after this date
                    # Or check if this job's duration is impossible based on dates
                    if start_dt and end_dt:
                        diff_months = (end_dt.year - start_dt.year) * 12 + (end_dt.month - start_dt.month)
                        declared_months = job.get("duration_months", 0)
                        if abs(diff_months - declared_months) > 3:
                            reasons.append(f"Job at {comp} dates mismatch: {start_str} to {end_str} is {diff_months}m, but declared {declared_months}m")

            # 3. Graduated recently but has massive YOE
            graduation_years = [e.get("end_year") for e in edu if e.get("end_year") is not None]
            max_grad_year = max(graduation_years) if graduation_years else None
            yoe = prof.get("years_of_experience", 0)
            if max_grad_year and yoe > (2026 - max_grad_year) + 2:
                degrees = [e.get("degree", "").lower() for e in edu]
                has_undergrad_only = any("b" in d for d in degrees) and not any("m" in d or "ph" in d or "doctor" in d for d in degrees)
                if has_undergrad_only and yoe > (2026 - max_grad_year) + 3:
                    reasons.append(f"Undergrad graduated in {max_grad_year} but has {yoe} YOE")

            # 4. Overlapping jobs / multiple current jobs
            current_jobs = [job for job in history if job.get("is_current") == True]
            if len(current_jobs) > 1:
                reasons.append(f"Multiple active current jobs: {[j.get('company') for j in current_jobs]}")

            if reasons:
                anomalies.append({
                    "id": cid,
                    "reasons": reasons,
                    "name": prof.get("anonymized_name"),
                    "yoe": yoe,
                    "title": prof.get("current_title")
                })
                
    print(f"Total processed: {count}")
    print(f"Found {len(anomalies)} anomalies in total.")
    
    # Save the anomalies to a file for review
    with open("anomalies_fixed.json", "w") as out_f:
        json.dump(anomalies, out_f, indent=2)
        
    reason_counts = Counter()
    for anom in anomalies:
        for r in anom["reasons"]:
            cat = r.split(":")[0]
            reason_counts[cat] += 1
            
    print("\nAnomaly category counts:")
    for cat, count in reason_counts.most_common():
        print(f"  {cat}: {count}")
        
    # Let's print examples of each category
    print("\nExamples of anomalies by category:")
    examples = defaultdict(list)
    for anom in anomalies:
        for r in anom["reasons"]:
            cat = r.split(":")[0]
            if len(examples[cat]) < 3:
                examples[cat].append((anom["id"], r, anom["name"], anom["title"]))
                
    for cat, ex_list in examples.items():
        print(f"\nCategory: {cat}")
        for cid, r, name, title in ex_list:
            print(f"  ID: {cid} | Name: {name} | Title: {title} | Details: {r}")

if __name__ == "__main__":
    scan_all()
