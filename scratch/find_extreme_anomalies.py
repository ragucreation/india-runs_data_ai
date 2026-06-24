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

def find_honeypots():
    print("Scanning for extreme anomalies (honeypots)...")
    
    # Pass 1: Gather company statistics to find company "founding" date or patterns
    company_starts = defaultdict(list)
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
                        company_starts[comp].append(dt)
                        
    # For each company, let's find the start dates distribution
    company_stats = {}
    for comp, dates in company_starts.items():
        dates.sort()
        # Find the 1st percentile or 5th percentile start date, and the absolute min start date
        n = len(dates)
        abs_min = dates[0]
        # If the company has multiple employees, let's look at the gap between the absolute min and the rest
        if n >= 5:
            # Earliest start date excluding the absolute earliest if it's a huge outlier
            # Or let's see if the company is a recent startup but someone worked there long ago
            # If 90% of employees started after 2023, but someone started in 2015, that's a red flag!
            percentile_10 = dates[int(n * 0.1)]
            company_stats[comp] = {
                "abs_min": abs_min,
                "p10": percentile_10,
                "count": n
            }
        else:
            company_stats[comp] = {
                "abs_min": abs_min,
                "p10": abs_min,
                "count": n
            }
            
    honeypots = []
    
    # Pass 2: Evaluate candidates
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
            
            # Check 1: expert/advanced skills with 0 duration_months
            expert_advanced_0_months = 0
            for sk in skills:
                if sk.get("proficiency") in ["expert", "advanced"] and sk.get("duration_months", 0) <= 0:
                    expert_advanced_0_months += 1
            # "expert" proficiency in 10 skills with 0 years used
            if expert_advanced_0_months >= 8:
                reasons.append(f"Honeypot Skill Check: {expert_advanced_0_months} expert/advanced skills with 0 months")
                
            # Check 2: 8 years of experience at a company founded 3 years ago
            # If the candidate's start date is way earlier than the 10th percentile start date for that company
            # AND the company was founded recently (e.g. 10th percentile is >= 2023)
            # AND the candidate worked there for a long time (e.g. >= 5 years)
            for job in history:
                comp = job.get("company")
                start_str = job.get("start_date")
                end_str = job.get("end_date")
                start_dt = parse_date(start_str)
                end_dt = parse_date(end_str) if end_str else datetime(2026, 6, 24)
                
                if comp and comp in company_stats:
                    stats = company_stats[comp]
                    # If 10th percentile is after 2022-12-31, meaning almost everyone started after 2023 (founded 3 years ago)
                    # but this candidate started before 2020-01-01 and worked for a long time
                    if stats["p10"] >= datetime(2023, 1, 1):
                        if start_dt and start_dt <= datetime(2020, 1, 1):
                            # Candidate started >= 3 years before anyone else, at a startup founded in 2023!
                            duration_yrs = (end_dt - start_dt).days / 365.25
                            if duration_yrs >= 5:
                                reasons.append(f"Honeypot Company Check: Worked at {comp} for {duration_yrs:.1f} yrs starting {start_str}, but company was founded recently (10th percentile start date {stats['p10'].strftime('%Y-%m-%d')})")
            
            # Check 3: Massive education/work timeline contradiction
            graduation_years = [e.get("end_year") for e in edu if e.get("end_year") is not None]
            max_grad_year = max(graduation_years) if graduation_years else None
            yoe = prof.get("years_of_experience", 0)
            if max_grad_year and yoe > (2026 - max_grad_year) + 7:
                # If they graduated with an undergrad degree in 2022 (4 years ago in 2026) but claim 14 YOE
                degrees = [e.get("degree", "").lower() for e in edu]
                has_undergrad_only = any("b" in d for d in degrees) and not any("m" in d or "ph" in d or "doctor" in d for d in degrees)
                if has_undergrad_only:
                    reasons.append(f"Honeypot Education Check: Undergrad graduated in {max_grad_year} but has {yoe} YOE (impossible timeline)")

            if reasons:
                honeypots.append({
                    "id": cid,
                    "reasons": reasons,
                    "name": prof.get("anonymized_name"),
                    "title": prof.get("current_title")
                })

    print(f"Total processed: {count}")
    print(f"Found {len(honeypots)} honeypots.")
    
    with open("honeypots.json", "w") as out_f:
        json.dump(honeypots, out_f, indent=2)
    print("Honeypots saved to honeypots.json")
    
    # Print examples of found honeypots
    for h in honeypots[:10]:
        print(f"\nCandidate: {h['id']} | Name: {h['name']} | Title: {h['title']}")
        for r in h['reasons']:
            print(f"  Reason: {r}")

if __name__ == "__main__":
    find_honeypots()
