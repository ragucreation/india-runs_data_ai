import json
import os

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

file_path = r"d:\Hackathon\india runs\DATA\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\candidates.jsonl"

with open(file_path, 'r', encoding='utf-8') as f:
    for line in f:
        if not line.strip():
            continue
        candidate = json.loads(line)
        if candidate["candidate_id"] == "CAND_0003582":
            print(json.dumps(candidate, indent=2))
            break
