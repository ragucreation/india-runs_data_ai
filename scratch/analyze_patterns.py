import json
import os
from collections import defaultdict, Counter
from datetime import datetime

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

file_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\candidates.jsonl"
sample_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\sample_candidates.json"

def parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except Exception:
        return None

def main():
    # 1. Look at company start date distributions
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
                        
    print("Company Earliest Start Date Distributions (top 15 companies by count):")
    sorted_comps = sorted(company_dates.items(), key=lambda x: len(x[1]), reverse=True)
    for comp, dates in sorted_comps[:15]:
        dates.sort()
        dates_str = [d.strftime("%Y-%m-%d") for d in dates]
        print(f"  Company: {comp} (Total employees in dataset: {len(dates)})")
        print(f"    Earliest 5 dates: {dates_str[:5]}")
        print(f"    Latest 5 dates: {dates_str[-5:]}")

    # 2. Skill assessment / proficiency distribution
    max_expert_0_months = 0
    max_skills_candidate = None
    
    # We want to count: for each candidate, how many skills have duration_months == 0
    # and what is the distribution of this count across all candidates?
    skills_0_months_counts = Counter()
    expert_advanced_0_months_counts = Counter()
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            skills = cand.get("skills", [])
            
            zero_m = sum(1 for s in skills if s.get("duration_months", 0) <= 0)
            skills_0_months_counts[zero_m] += 1
            
            exp_adv_zero = sum(1 for s in skills if s.get("proficiency") in ["expert", "advanced"] and s.get("duration_months", 0) <= 0)
            expert_advanced_0_months_counts[exp_adv_zero] += 1
            
            if exp_adv_zero > max_expert_0_months:
                max_expert_0_months = exp_adv_zero
                max_skills_candidate = cand["candidate_id"]
                
    print("\nSkills with 0 months count distribution per candidate:")
    for count, freq in sorted(skills_0_months_counts.items()):
        print(f"  {count} skills with 0 months: {freq} candidates")
        
    print("\nExpert/Advanced skills with 0 months count distribution:")
    for count, freq in sorted(expert_advanced_0_months_counts.items()):
        print(f"  {count} expert/adv skills with 0 months: {freq} candidates")
        
    print(f"\nMax expert/adv skills with 0 months: {max_expert_0_months} (Candidate ID: {max_skills_candidate})")

    # Let's inspect the candidate with the max expert/adv skills with 0 months
    if max_skills_candidate:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                cand = json.loads(line)
                if cand["candidate_id"] == max_skills_candidate:
                    print(f"\nDetails for Candidate {max_skills_candidate}:")
                    print(f"Name: {cand['profile']['anonymized_name']}")
                    print(f"Skills:")
                    for s in cand['skills']:
                        print(f"  {s['name']}: {s['proficiency']} ({s.get('duration_months')} months)")
                    break

if __name__ == "__main__":
    main()
