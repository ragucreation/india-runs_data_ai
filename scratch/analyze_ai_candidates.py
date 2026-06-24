import json
import os
from collections import Counter

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

file_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\candidates.jsonl"

def main():
    print("Analyzing candidate pool for AI/ML profiles...")
    
    # Track counts
    total = 0
    ai_title_count = 0
    ai_history_count = 0
    consulting_history_count = 0
    
    # We want to see which titles are AI-related
    ai_titles = ["AI Engineer", "ML Engineer", "Machine Learning Engineer", 
                 "Senior AI Engineer", "Senior ML Engineer", "Senior Machine Learning Engineer",
                 "Data Scientist", "Senior Data Scientist", "Applied ML Engineer",
                 "NLP Engineer", "Search Engineer", "Recommendation Systems Engineer"]
                 
    consulting_companies = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini", "Tech Mahindra", "Genpact AI"]
    
    title_freq = Counter()
    yoe_list = []
    location_freq = Counter()
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            total += 1
            cid = cand["candidate_id"]
            prof = cand.get("profile", {})
            history = cand.get("career_history", [])
            
            title = prof.get("current_title", "")
            title_freq[title] += 1
            
            # Check if current title is AI-related
            is_ai_title = any(t.lower() in title.lower() for t in ["ai", "ml", "machine learning", "data scientist", "nlp", "recommendation", "search"])
            if is_ai_title:
                ai_title_count += 1
                yoe_list.append(prof.get("years_of_experience", 0))
                location_freq[prof.get("location", "")] += 1
                
            # Check if ever worked at consulting company
            ever_consulting = False
            for job in history:
                comp = job.get("company", "")
                if any(c in comp for c in consulting_companies):
                    ever_consulting = True
                    break
            if ever_consulting:
                consulting_history_count += 1
                
            if total % 20000 == 0:
                print(f"Processed {total} candidates...")
                
    print(f"\nTotal Candidates: {total}")
    print(f"Candidates with AI-related current titles: {ai_title_count} ({ai_title_count/total*100:.2f}%)")
    print(f"Candidates who ever worked at consulting: {consulting_history_count} ({consulting_history_count/total*100:.2f}%)")
    
    print("\nTop AI Titles:")
    for t, c in title_freq.most_common(15):
        if any(x.lower() in t.lower() for x in ["ai", "ml", "machine learning", "data scientist", "nlp", "recommendation", "search"]):
            print(f"  {t}: {c}")
            
    print("\nAI Candidates Years of Experience (YoE) distribution:")
    yoe_counts = Counter(round(y) for y in yoe_list)
    for y, c in sorted(yoe_counts.items()):
        print(f"  {y} YOE: {c} candidates")
        
    print("\nTop locations for AI candidates:")
    for loc, c in location_freq.most_common(10):
        print(f"  {loc}: {c}")

if __name__ == "__main__":
    main()
