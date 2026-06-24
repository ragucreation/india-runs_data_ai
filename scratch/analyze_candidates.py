import json
import os
from collections import Counter

# Set working directory to the script's directory
script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

# Set path to the large candidates.jsonl file
file_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\candidates.jsonl"

def analyze_candidates(limit=5000):
    print(f"Analyzing first {limit} candidates...")
    
    count = 0
    skills_counter = Counter()
    industries_counter = Counter()
    companies_counter = Counter()
    job_titles_counter = Counter()
    locations_counter = Counter()
    countries_counter = Counter()
    
    # We will track potential anomalies/honeypots
    anomalies = []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            
            candidate = json.loads(line)
            count += 1
            cid = candidate["candidate_id"]
            prof = candidate["profile"]
            history = candidate["career_history"]
            edu = candidate["education"]
            skills = candidate["skills"]
            signals = candidate["redrob_signals"]
            
            # Record frequencies
            job_titles_counter[prof.get("current_title")] += 1
            companies_counter[prof.get("current_company")] += 1
            industries_counter[prof.get("current_industry")] += 1
            locations_counter[prof.get("location")] += 1
            countries_counter[prof.get("country")] += 1
            
            for sk in skills:
                skills_counter[sk.get("name")] += 1
                
            # Let's inspect some potential honeypot indicators:
            # 1. Expert/advanced proficiency with 0 or very small duration_months
            expert_0_months = []
            for sk in skills:
                if sk.get("proficiency") in ["expert", "advanced"] and sk.get("duration_months", 0) <= 0:
                    expert_0_months.append(sk.get("name"))
                    
            # 2. Total years of experience vs years since graduation
            graduation_years = [e.get("end_year") for e in edu if e.get("end_year") is not None]
            max_grad_year = max(graduation_years) if graduation_years else None
            current_year = 2026
            years_since_grad = (current_year - max_grad_year) if max_grad_year else None
            yoe = prof.get("years_of_experience", 0)
            
            grad_anomaly = False
            if years_since_grad is not None and yoe > years_since_grad + 2:
                grad_anomaly = True
                
            # Let's collect cases where expert skills have 0 duration_months
            if expert_0_months:
                anomalies.append({
                    "id": cid,
                    "type": "expert_0_months",
                    "details": f"Expert/advanced with 0 months: {expert_0_months[:3]}",
                    "candidate": candidate
                })
            elif grad_anomaly and yoe > 10 and years_since_grad is not None and years_since_grad < 3:
                anomalies.append({
                    "id": cid,
                    "type": "grad_anomaly",
                    "details": f"Graduated in {max_grad_year} ({years_since_grad} yrs ago) but has {yoe} YOE",
                    "candidate": candidate
                })
                
            if count >= limit:
                break
                
    print(f"Total processed: {count}")
    print("\nMost common current titles:")
    for title, cnt in job_titles_counter.most_common(15):
        print(f"  {title}: {cnt}")
        
    print("\nMost common skills:")
    for skill, cnt in skills_counter.most_common(15):
        print(f"  {skill}: {cnt}")
        
    print("\nMost common locations:")
    for loc, cnt in locations_counter.most_common(15):
        print(f"  {loc}: {cnt}")
        
    print("\nMost common countries:")
    for country, cnt in countries_counter.most_common(15):
        print(f"  {country}: {cnt}")

    print(f"\nFound {len(anomalies)} potential anomalies in first {limit} candidates.")
    print("Examples of anomalies:")
    for anom in anomalies[:5]:
        print(f"  ID: {anom['id']} | Type: {anom['type']} | Details: {anom['details']}")
        p = anom['candidate']['profile']
        print(f"    Name: {p.get('anonymized_name')} | Title: {p.get('current_title')} | YOE: {p.get('years_of_experience')}")
        
if __name__ == "__main__":
    analyze_candidates(5000)
