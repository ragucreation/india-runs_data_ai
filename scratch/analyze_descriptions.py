import json
import os
from collections import defaultdict, Counter

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

file_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\candidates.jsonl"

def main():
    print("Analyzing job descriptions and titles...")
    
    # Map from job description to a list/Counter of job titles paired with it
    desc_to_titles = defaultdict(Counter)
    
    count = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            count += 1
            for job in cand.get("career_history", []):
                title = job.get("title")
                desc = job.get("description")
                if title and desc:
                    # Strip whitespace and make lowercase to normalize
                    desc_norm = desc.strip()
                    desc_to_titles[desc_norm][title] += 1
                    
            if count >= 20000: # Scan first 20K candidates first for speed
                break
                
    print(f"Scanned {count} candidates.")
    print(f"Total unique descriptions: {len(desc_to_titles)}")
    
    # Print descriptions that are paired with different titles
    mismatches = 0
    checked_descs = 0
    for desc, titles_counter in list(desc_to_titles.items())[:20]:
        checked_descs += 1
        print(f"\nDescription: {desc[:100]}...")
        print(f"  Paired titles:")
        for t, c in titles_counter.items():
            print(f"    - {t}: {c} times")
        if len(titles_counter) > 1:
            mismatches += 1
            
    print(f"\nOut of first {checked_descs} descriptions, {mismatches} are paired with multiple titles.")

if __name__ == "__main__":
    main()
