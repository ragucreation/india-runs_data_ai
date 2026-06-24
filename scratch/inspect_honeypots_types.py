import json
import os

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

with open("honeypots_strict.json", "r") as f:
    honeypots = json.load(f)
    
rules_counts = {
    "skills": 0,
    "company": 0,
    "education": 0
}

for h in honeypots:
    for r in h["reasons"]:
        if "Expert skills" in r:
            rules_counts["skills"] += 1
        elif "next employee started" in r:
            rules_counts["company"] += 1
        elif "college" in r:
            rules_counts["education"] += 1

print("Strict Honeypot Rules Matches:")
for k, v in rules_counts.items():
    print(f"  {k}: {v}")
