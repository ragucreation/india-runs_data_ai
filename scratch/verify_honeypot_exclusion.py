import json
import csv
import os

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

csv_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\team_antigravity.csv"
honeypots_strict_path = "honeypots_strict.json"
honeypots_general_path = "honeypots.json"

def main():
    print("Verifying that no honeypots are present in the top 100...")
    
    # Load top 100 candidate IDs from CSV
    top_100_ids = set()
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            if row:
                top_100_ids.add(row[0])
                
    print(f"Top 100 candidate IDs loaded: {len(top_100_ids)}")
    
    # Load strict honeypots
    strict_hp_ids = set()
    if os.path.exists(honeypots_strict_path):
        with open(honeypots_strict_path, 'r') as f:
            strict_hp = json.load(f)
            for h in strict_hp:
                strict_hp_ids.add(h["id"])
        print(f"Strict honeypots loaded: {len(strict_hp_ids)}")
    else:
        print("Strict honeypots file not found.")
        
    # Load general honeypots/anomalies
    general_hp_ids = set()
    if os.path.exists(honeypots_general_path):
        with open(honeypots_general_path, 'r') as f:
            general_hp = json.load(f)
            for h in general_hp:
                general_hp_ids.add(h["id"])
        print(f"General honeypots/anomalies loaded: {len(general_hp_ids)}")
    else:
        print("General honeypots/anomalies file not found.")
        
    # Check intersections
    overlap_strict = top_100_ids.intersection(strict_hp_ids)
    overlap_general = top_100_ids.intersection(general_hp_ids)
    
    print("\nResults:")
    print(f"  Overlap with strict honeypots: {len(overlap_strict)}")
    if overlap_strict:
        print(f"    IDs: {overlap_strict}")
        
    print(f"  Overlap with general honeypots/anomalies: {len(overlap_general)}")
    if overlap_general:
        print(f"    IDs: {overlap_general}")
        
    if len(overlap_strict) == 0 and len(overlap_general) == 0:
        print("\nSUCCESS: 0 honeypot candidates found in the top 100. The submission is clean!")
    else:
        print("\nWARNING: Some flagged anomalies are in the top 100. Double check if they are true honeypots.")

if __name__ == "__main__":
    main()
