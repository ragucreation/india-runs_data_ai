import json
import os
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

# List of consulting companies
CONSULTING_COMPANIES = {"TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini", "Tech Mahindra", "Genpact AI"}

# AI/ML keywords for skills
AI_KEYWORDS = {
    "nlp", "embeddings", "retrieval", "vector database", "pinecone", "weaviate", "qdrant", "milvus",
    "opensearch", "elasticsearch", "faiss", "llm", "fine-tuning", "lora", "qlora", "peft", 
    "ranking", "learning to rank", "xgboost", "lightgbm", "recommendation systems", "search", 
    "ndcg", "mrr", "map", "evaluation frameworks", "a/b testing", "machine learning", "deep learning",
    "pytorch", "tensorflow", "scikit-learn"
}

def is_honeypot(cand):
    # Check 1: Expert/Advanced skills with 0 months
    # (If a candidate has 3 or more expert/advanced skills with 0 months, they are a honeypot)
    expert_0_months = 0
    for sk in cand.get("skills", []):
        if sk.get("proficiency") in ["expert", "advanced"] and sk.get("duration_months", 0) <= 0:
            expert_0_months += 1
    if expert_0_months >= 3:
        return True, "Skill 0 months anomaly"
        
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
            return True, f"Education timeline anomaly: worked in {earliest_job_year}, college in {min_edu_start}"
            
    # Check 3: Undergrad only but has massive YOE compared to graduation year
    # (Graduated in 2022, YOE is 12 years: impossible timeline since 2026 - 2022 = 4 years of real post-grad)
    graduation_years = [e.get("end_year") for e in edu if e.get("end_year") is not None]
    max_grad_year = max(graduation_years) if graduation_years else None
    yoe = cand.get("profile", {}).get("years_of_experience", 0)
    if max_grad_year and yoe > (2026 - max_grad_year) + 5:
        degrees = [e.get("degree", "").lower() for e in edu]
        has_undergrad_only = any("b" in d for d in degrees) and not any("m" in d or "ph" in d or "doctor" in d for d in degrees)
        if has_undergrad_only:
            return True, f"Undergrad YOE anomaly: graduated in {max_grad_year} but has {yoe} YOE"
            
    return False, ""

def score_candidate(cand):
    prof = cand.get("profile", {})
    history = cand.get("career_history", [])
    edu = cand.get("education", [])
    skills = cand.get("skills", [])
    signals = cand.get("redrob_signals", {})
    
    # 1. Title Fit Score (Max 30)
    title = prof.get("current_title", "")
    title_score = 0
    # Prefer exact senior AI/ML roles
    title_lower = title.lower()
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
            
    # If the title is non-tech (Marketing, Accountant, Civil, etc.), title_score is 0
    non_tech_titles = ["marketing", "accountant", "civil", "graphic", "operations", "content", "customer", "sales", "hr", "qa", "test", "manual tester"]
    if any(x in title_lower for x in non_tech_titles):
        title_score = 0

    # 2. Years of Experience (YoE) Score (Max 15)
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
    # Pune or Noida are preferred
    if "pune" in loc.lower() or "noida" in loc.lower():
        loc_score = 15
    # Other acceptable Indian cities
    elif any(city in loc.lower() for city in ["delhi", "mumbai", "hyderabad", "bangalore", "ncr", "gurgaon", "coimbatore", "chennai", "kolkata", "trivandrum", "jaipur"]):
        if willing_relocate:
            loc_score = 12
        else:
            loc_score = 10
    else:
        # Other locations in India
        if country.lower() == "india":
            if willing_relocate:
                loc_score = 8
            else:
                loc_score = 5
        else:
            # Outside India
            loc_score = 2

    # 4. Career History / Company Type Score (Max 15)
    # Check if they have only worked at consulting companies
    companies_worked = [job.get("company", "") for job in history]
    is_consulting_list = [any(c in comp for c in CONSULTING_COMPANIES) for comp in companies_worked]
    
    career_score = 15
    if all(is_consulting_list) and len(is_consulting_list) > 0:
        # Worked ONLY at consulting companies - high penalty
        career_score = 0
    elif any(is_consulting_list):
        # Worked at some consulting, but has prior/other product experience
        # Is current company consulting?
        current_job = next((job for job in history if job.get("is_current")), None)
        if current_job and any(c in current_job.get("company", "") for c in CONSULTING_COMPANIES):
            # Currently at consulting - slight penalty
            career_score = 10
        else:
            career_score = 12
            
    # Check if they are a "title-chaser" (switch companies every 1.5 years on average)
    if len(history) >= 3:
        durations = [job.get("duration_months", 0) for job in history]
        avg_duration = sum(durations) / len(durations) if durations else 0
        if avg_duration < 18:
            career_score = max(0, career_score - 5) # penalty for job hopping

    # 5. Skill Fit Score (Max 15)
    # Score based on how many core AI/ML skills they have, and their proficiency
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
    
    # Cap skill score at 15
    skill_score = min(15, skill_score)
    
    # 6. Behavioral Signals Modifier (Multiplicative or Additive, Max 10)
    # Let's use an additive behavioral score (max 10 points)
    behavior_score = 0
    
    # Active recently (last_active_date)
    # In 2026, active in 2026 is good, active in 2025 is less good
    last_active = signals.get("last_active_date", "")
    if last_active:
        if last_active.startswith("2026"):
            # Extract month
            month = int(last_active.split("-")[1])
            if month >= 4: # Active in last 3 months (April, May, June 2026)
                behavior_score += 3
            else:
                behavior_score += 2
        else:
            behavior_score += 0.5
            
    # Open to work flag
    if signals.get("open_to_work_flag", False):
        behavior_score += 2
        
    # Recruiter response rate
    response_rate = signals.get("recruiter_response_rate", 0)
    behavior_score += response_rate * 3 # up to 3 points
    
    # Avg response time
    resp_time = signals.get("avg_response_time_hours", 48)
    if resp_time <= 2:
        behavior_score += 1
    elif resp_time <= 24:
        behavior_score += 0.5
        
    # Interview completion rate
    int_comp = signals.get("interview_completion_rate", 0)
    behavior_score += int_comp * 1 # up to 1 point
    
    # Offer acceptance rate
    offer_acc = signals.get("offer_acceptance_rate", 0)
    if offer_acc > 0:
        behavior_score += offer_acc * 1 # up to 1 point
        
    # Total Base Score = Title (30) + YoE (15) + Location (15) + Career (15) + Skill (15) + Behavior (10) = 100
    total_score = title_score + yoe_score + loc_score + career_score + skill_score + behavior_score
    
    # Standardize score to range [0.1, 0.999]
    final_score = total_score / 100.0
    # Ensure it's inside bounds
    final_score = min(0.999, max(0.01, final_score))
    
    # Construct reasoning
    # 1-2 sentences summarizing key facts and fit
    core_skills_summary = [s.get("name") for s in skills if any(kw in s.get("name", "").lower() for kw in AI_KEYWORDS)][:4]
    skills_str = ", ".join(core_skills_summary)
    reasoning = f"{title} with {yoe:.1f} YOE. Core skills: {skills_str}. Location: {loc}. Notice: {signals.get('notice_period_days')} days. Response rate: {response_rate*100:.0f}%."
    
    return final_score, reasoning

def test_ranking():
    candidates_scored = []
    
    count = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            count += 1
            cid = cand["candidate_id"]
            
            # Check if honeypot
            is_hp, hp_reason = is_honeypot(cand)
            if is_hp:
                continue
                
            # Score
            score, reasoning = score_candidate(cand)
            
            # We only keep candidates with score > 0.4 and who have AI titles or matching skills to check
            title = cand.get("profile", {}).get("current_title", "").lower()
            is_ai_title = any(x in title for x in ["ai", "ml", "machine learning", "data scientist", "nlp", "recommendation", "search"])
            
            if is_ai_title:
                candidates_scored.append((cid, score, reasoning, cand))
                
    print(f"Total candidates analyzed: {count}")
    print(f"Total AI candidates scored (excluding honeypots): {len(candidates_scored)}")
    
    # Sort by score descending, tie break by candidate_id ascending
    candidates_scored.sort(key=lambda x: (-x[1], x[0]))
    
    print("\nTOP 10 CANDIDATES:")
    for idx, (cid, score, reasoning, cand) in enumerate(candidates_scored[:10]):
        prof = cand["profile"]
        signals = cand["redrob_signals"]
        print(f"\n{idx+1}. ID: {cid} | Score: {score:.4f} | Name: {prof.get('anonymized_name')}")
        print(f"   Title: {prof.get('current_title')} | YOE: {prof.get('years_of_experience')} | Location: {prof.get('location')} | Country: {prof.get('country')}")
        print(f"   Last Active: {signals.get('last_active_date')} | Open to work: {signals.get('open_to_work_flag')} | Response Rate: {signals.get('recruiter_response_rate')}")
        print(f"   Reasoning: {reasoning}")
        print(f"   Skills: {[s.get('name') for s in cand.get('skills', [])]}")
        print(f"   History: {[(j.get('company'), j.get('title'), j.get('duration_months')) for j in cand.get('career_history', [])]}")

if __name__ == "__main__":
    test_ranking()
