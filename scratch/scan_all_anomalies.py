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

def scan_all():
    print("Scanning all 100,000 candidates...")
    
    # Track company start dates across all candidates
    # company_name -> list of start dates
    company_start_dates = defaultdict(list)
    
    # We will do a two-pass scan.
    # Pass 1: Collect metadata like company start dates, education bounds, etc.
    candidates = []
    
    # Since 100K JSON objects in memory might take ~600MB, it's totally fine to load them
    # but to be memory efficient and safe, we can collect key stats first.
    count = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            count += 1
            cid = cand["candidate_id"]
            
            # Extract company start dates from career history
            for job in cand.get("career_history", []):
                company = job.get("company")
                start_str = job.get("start_date")
                if company and start_str:
                    company_start_dates[company].append(start_str)
                    
            if count % 20000 == 0:
                print(f"Pass 1: Processed {count} candidates...")

    print(f"Pass 1 complete. Total unique companies: {len(company_start_dates)}")
    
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
            
            # Anomaly 1: Skills keyword stuffing / impossible proficiency
            # "expert" proficiency in 10 skills with 0 years used
            # Let's count how many expert/advanced skills have 0 duration_months
            expert_advanced_0_months = 0
            for sk in skills:
                if sk.get("proficiency") in ["expert", "advanced"] and sk.get("duration_months", 0) <= 0:
                    expert_advanced_0_months += 1
            if expert_advanced_0_months >= 5: # Threshold of 5 or more to see
                reasons.append(f"Expert/Advanced skills with 0 months: {expert_advanced_0_months}")
                
            # Anomaly 2: 8 years of experience at a company founded 3 years ago
            # Let's check if the candidate has worked at any company for a duration longer than
            # the time elapsed since the company's "founding" (earliest start date in the dataset)
            for job in history:
                comp = job.get("company")
                start_str = job.get("start_date")
                end_str = job.get("end_date")
                
                # If there's an active job, we can assume end_date is now (say, mid-2026)
                start_dt = parse_date(start_str)
                end_dt = parse_date(end_str) if end_str else datetime(2026, 6, 24)
                
                if comp and comp in company_earliest_start:
                    earliest = company_earliest_start[comp]
                    # If this candidate's start date is significantly before the earliest start date of *almost everyone else*
                    # Wait, the earliest start date we computed is the absolute minimum across the dataset.
                    # If the company was founded 3 years ago, then the absolute minimum start date across the dataset
                    # would be 3 years ago (say, 2023). So earliest is 2023.
                    # If a candidate claims to start in 2015, then start_dt (2015) < earliest (2023).
                    # Wait! If start_dt < earliest, then that candidate's start_dt would be the earliest!
                    # So company_earliest_start[comp] would be 2015.
                    # In that case, we need to check if the candidate's start date is an outlier compared to other candidates' start dates at the same company.
                    # Let's check if the candidate's start date is, say, years earlier than the 5th percentile of start dates at that company.
                    pass
                
                # Let's check individual job duration contradictions
                if start_dt and end_dt:
                    diff_months = (end_dt.year - start_dt.year) * 12 + (end_dt.month - start_dt.month)
                    declared_months = job.get("duration_months", 0)
                    if abs(diff_months - declared_months) > 3: # allow some leeway
                        reasons.append(f"Job at {comp} dates don't match duration: {start_str} to {end_str} is {diff_months} months, but declared {declared_months} months")

            # Anomaly 3: Graduated recently but has massive YOE
            graduation_years = [e.get("end_year") for e in edu if e.get("end_year") is not None]
            max_grad_year = max(graduation_years) if graduation_years else None
            yoe = prof.get("years_of_experience", 0)
            if max_grad_year and yoe > (2026 - max_grad_year) + 2:
                # If they have worked for 10 years but graduated in 2024
                # Exception: unless they had a previous degree. Let's check if they did a Ph.D. or Master's.
                # If they only have a Bachelor's, it's very anomalous.
                degrees = [e.get("degree", "").lower() for e in edu]
                has_undergrad_only = any("b" in d for d in degrees) and not any("m" in d or "ph" in d or "doctor" in d for d in degrees)
                if has_undergrad_only and yoe > (2026 - max_grad_year) + 3:
                    reasons.append(f"Undergrad graduated in {max_grad_year} but has {yoe} YOE")

            # Anomaly 4: Overlapping jobs
            # If two jobs overlap significantly in time where both are full-time or the sum of durations is impossible
            # Let's check if they have multiple current jobs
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
                
            if count % 20000 == 0:
                print(f"Pass 2: Processed {count} candidates...")
                
    print(f"Found {len(anomalies)} anomalies in total.")
    
    # Save the anomalies to a file for review
    with open("anomalies.json", "w") as out_f:
        json.dump(anomalies, out_f, indent=2)
    print("Anomalies saved to anomalies.json")
    
    # Let's print summary of reasons
    reason_counts = Counter()
    for anom in anomalies:
        for r in anom["reasons"]:
            # category of reason
            cat = r.split(":")[0]
            reason_counts[cat] += 1
            
    print("\nAnomaly category counts:")
    for cat, count in reason_counts.most_common():
        print(f"  {cat}: {count}")

if __name__ == "__main__":
    scan_all()
