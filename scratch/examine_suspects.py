import json
import os

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

file_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\candidates.jsonl"

suspects = ["CAND_0000435", "CAND_0016000"]

with open(file_path, 'r', encoding='utf-8') as f:
    for line in f:
        if not line.strip():
            continue
        cand = json.loads(line)
        if cand["candidate_id"] in suspects:
            print("="*60)
            print(f"CANDIDATE ID: {cand['candidate_id']}")
            print("="*60)
            print(json.dumps(cand, indent=2))
            print("\n")
