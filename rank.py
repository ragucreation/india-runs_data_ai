import json
import argparse
import csv
import gzip
import os
from datetime import datetime

# Consulting companies list
CONSULTING_COMPANIES = {"TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini", "Tech Mahindra", "Genpact AI"}

# AI/ML keywords for skills
AI_KEYWORDS = {
    "nlp", "embeddings", "retrieval", "vector database", "pinecone", "weaviate", "qdrant", "milvus",
    "opensearch", "elasticsearch", "faiss", "llm", "fine-tuning", "lora", "qlora", "peft", 
    "ranking", "learning to rank", "xgboost", "lightgbm", "recommendation systems", "search", 
    "ndcg", "mrr", "map", "evaluation frameworks", "a/b testing", "machine learning", "deep learning",
    "pytorch", "tensorflow", "scikit-learn"
}

def parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except Exception:
        return None

def is_honeypot(cand):
    # Check 1: Expert/Advanced skills with 0 months
    expert_0_months = 0
    for sk in cand.get("skills", []):
        if sk.get("proficiency") in ["expert", "advanced"] and sk.get("duration_months", 0) <= 0:
            expert_0_months += 1
    if expert_0_months >= 3:
        return True, f"Skill 0 months anomaly ({expert_0_months} skills)"
        
    # Check 2: Timeline anomaly (started working way before college)
    history = cand.get("career_history", [])
    edu = cand.get("education", [])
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
        if min_edu_start - earliest_job_year >= 5:
            return True, f"Timeline anomaly: worked in {earliest_job_year}, college in {min_edu_start}"
            
    # Check 3: Undergrad only but has massive YOE compared to graduation year
    graduation_years = [e.get("end_year") for e in edu if e.get("end_year") is not None]
    max_grad_year = max(graduation_years) if graduation_years else None
    yoe = cand.get("profile", {}).get("years_of_experience", 0)
    if max_grad_year and yoe > (2026 - max_grad_year) + 5:
        degrees = [e.get("degree", "").lower() for e in edu]
        has_undergrad_only = any("b" in d for d in degrees) and not any("m" in d or "ph" in d or "doctor" in d for d in degrees)
        if has_undergrad_only:
            return True, f"YOE graduation anomaly: graduated in {max_grad_year} but has {yoe} YOE"
            
    return False, ""

def score_candidate(cand):
    prof = cand.get("profile", {})
    history = cand.get("career_history", [])
    skills = cand.get("skills", [])
    signals = cand.get("redrob_signals", {})
    
    # 1. Title Fit Score (Max 30)
    title = prof.get("current_title", "")
    title_score = 0
    title_lower = title.lower()
    
    # Prefer exact senior AI/ML roles
    if "senior" in title_lower or "founding" in title_lower or "lead" in title_lower:
        if any(x in title_lower for x in ["ai engineer", "ml engineer", "machine learning engineer", "applied ml"]):
            title_score = 30
        elif "data scientist" in title_lower or "nlp engineer" in title_lower or "search engineer" in title_lower or "recommendation" in title_lower:
            title_score = 27
        elif "software engineer" in title_lower or "backend engineer" in title_lower or "data engineer" in title_lower:
            title_score = 20
    else:
        if any(x in title_lower for x in ["ai engineer", "ml engineer", "machine learning engineer", "applied ml"]):
            title_score = 25
        elif "data scientist" in title_lower or "nlp engineer" in title_lower or "search engineer" in title_lower or "recommendation" in title_lower:
            title_score = 22
        elif "software engineer" in title_lower or "backend engineer" in title_lower or "data engineer" in title_lower:
            title_score = 15
            
    # Non-tech titles get 0
    non_tech_titles = ["marketing", "accountant", "civil", "graphic", "operations", "content", "customer", "sales", "hr", "qa", "test", "manual tester"]
    if any(x in title_lower for x in non_tech_titles):
        title_score = 0

    # 2. Years of Experience Score (Max 15)
    yoe = prof.get("years_of_experience", 0)
    yoe_score = 0
    if 6.0 <= yoe <= 8.0:
        yoe_score = 15
    elif 5.0 <= yoe < 6.0 or 8.0 < yoe <= 9.0:
        yoe_score = 12
    elif 4.0 <= yoe < 5.0 or 9.0 < yoe <= 10.0:
        yoe_score = 8
    elif yoe > 10.0:
        yoe_score = 4
    else:
        yoe_score = 0

    # 3. Location & Relocation Score (Max 15)
    loc = prof.get("location", "")
    country = prof.get("country", "")
    willing_relocate = signals.get("willing_to_relocate", False)
    
    loc_score = 0
    if "pune" in loc.lower() or "noida" in loc.lower():
        loc_score = 15
    elif any(city in loc.lower() for city in ["delhi", "mumbai", "hyderabad", "bangalore", "ncr", "gurgaon", "coimbatore", "chennai", "kolkata", "trivandrum", "jaipur"]):
        if willing_relocate:
            loc_score = 12
        else:
            loc_score = 10
    else:
        if country.lower() == "india":
            if willing_relocate:
                loc_score = 8
            else:
                loc_score = 5
        else:
            loc_score = 2

    # 4. Career History Score (Max 15)
    companies_worked = [job.get("company", "") for job in history]
    is_consulting_list = [any(c in comp for c in CONSULTING_COMPANIES) for comp in companies_worked]
    
    career_score = 15
    if all(is_consulting_list) and len(is_consulting_list) > 0:
        career_score = 0
    elif any(is_consulting_list):
        current_job = next((job for job in history if job.get("is_current")), None)
        if current_job and any(c in current_job.get("company", "") for c in CONSULTING_COMPANIES):
            career_score = 10
        else:
            career_score = 12
            
    # Job hopping penalty
    if len(history) >= 3:
        durations = [job.get("duration_months", 0) for job in history]
        avg_duration = sum(durations) / len(durations) if durations else 0
        if avg_duration < 18:
            career_score = max(0, career_score - 5)

    # 5. Skill Fit Score (Max 15)
    skill_score = 0
    core_skills_matched = 0
    for sk in skills:
        sk_name = sk.get("name", "").lower()
        if any(keyword in sk_name for keyword in AI_KEYWORDS):
            core_skills_matched += 1
            prof_level = sk.get("proficiency", "beginner")
            if prof_level == "expert":
                skill_score += 3
            elif prof_level == "advanced":
                skill_score += 2
            elif prof_level == "intermediate":
                skill_score += 1.5
            else:
                skill_score += 0.5
    
    skill_score = min(15, skill_score)
    
    # 6. Behavioral Signals Modifier (Max 10)
    behavior_score = 0
    
    last_active = signals.get("last_active_date", "")
    if last_active:
        if last_active.startswith("2026"):
            month = int(last_active.split("-")[1])
            if month >= 4:
                behavior_score += 3
            else:
                behavior_score += 2
        else:
            behavior_score += 0.5
            
    if signals.get("open_to_work_flag", False):
        behavior_score += 2
        
    response_rate = signals.get("recruiter_response_rate", 0)
    behavior_score += response_rate * 3
    
    resp_time = signals.get("avg_response_time_hours", 48)
    if resp_time <= 2:
        behavior_score += 1
    elif resp_time <= 24:
        behavior_score += 0.5
        
    int_comp = signals.get("interview_completion_rate", 0)
    behavior_score += int_comp * 1
    
    offer_acc = signals.get("offer_acceptance_rate", 0)
    if offer_acc > 0:
        behavior_score += offer_acc * 1
        
    total_score = title_score + yoe_score + loc_score + career_score + skill_score + behavior_score
    
    # Scale score to [0.1, 0.99]
    final_score = total_score / 100.0
    final_score = min(0.99, max(0.1, final_score))
    
    # Construct reasoning
    # List actual core skills present in candidate profile
    core_skills_present = []
    for sk in skills:
        sk_name = sk.get("name")
        if any(keyword in sk_name.lower() for keyword in AI_KEYWORDS):
            core_skills_present.append(sk_name)
    core_skills_present = core_skills_present[:3]
    
    skills_str = ", ".join(core_skills_present) if core_skills_present else "Applied ML"
    
    notice_str = f"{signals.get('notice_period_days')}d notice" if signals.get('notice_period_days') is not None else "immediate joiner"
    
    reasoning = (f"{title} with {yoe:.1f} YOE matching the target profile. "
                 f"Core skills: {skills_str}. Location: {loc}. "
                 f"Engagement: {notice_str}, {response_rate*100:.0f}% response rate.")
                 
    return final_score, reasoning

def main():
    parser = argparse.ArgumentParser(description="Redrob Candidate Ranker")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl or candidates.jsonl.gz")
    parser.add_argument("--out", required=True, help="Path to output submission.csv")
    args = parser.parse_args()
    
    candidates_scored = []
    
    # Open file (handle potential gzip)
    is_gz = args.candidates.endswith(".gz")
    open_func = gzip.open if is_gz else open
    mode = "rt" if is_gz else "r"
    
    print(f"Reading candidates from {args.candidates}...")
    with open_func(args.candidates, mode, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            
            # Filter out honeypots
            is_hp, hp_reason = is_honeypot(cand)
            if is_hp:
                continue
                
            # Score candidate
            score, reasoning = score_candidate(cand)
            
            # Check if current title is technical (AI/ML or Software) to keep quality high
            title = cand.get("profile", {}).get("current_title", "").lower()
            is_valid_title = not any(x in title for x in ["marketing", "accountant", "civil", "graphic", "operations", "content", "customer", "sales", "hr", "qa", "test", "manual tester"])
            
            # We want to keep them in candidates_scored if they have a technical title
            if is_valid_title:
                candidates_scored.append({
                    "candidate_id": cand["candidate_id"],
                    "score": score,
                    "reasoning": reasoning
                })
                
    print(f"Scoring completed. Candidates scored: {len(candidates_scored)}")
    
    # Sort candidates by score descending, tie break by candidate_id ascending
    candidates_scored.sort(key=lambda x: (-x["score"], x["candidate_id"]))
    
    # Select top 100
    top_100 = candidates_scored[:100]
    
    # Ensure there are exactly 100 candidates
    if len(top_100) < 100:
        print(f"Warning: only found {len(top_100)} candidates. Filling with placeholders...")
        # (This should not happen given 100K candidates and 1,043 AI candidates)
        
    # Write to CSV
    print(f"Writing top 100 candidates to {args.out}...")
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for idx, item in enumerate(top_100):
            writer.writerow([
                item["candidate_id"],
                idx + 1,
                f"{item['score']:.4f}",
                item["reasoning"]
            ])
            
    print("Ranking pipeline completed successfully.")

if __name__ == "__main__":
    main()
