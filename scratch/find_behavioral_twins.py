import json
import os
from collections import defaultdict, Counter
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

def main():
    print("Analyzing candidate signals and twins...")
    
    # Track summary text to find duplicates
    summary_to_ids = defaultdict(list)
    name_to_ids = defaultdict(list)
    
    # Signal distributions
    active_dates = []
    response_rates = []
    open_to_work_counts = Counter()
    willing_relocate_counts = Counter()
    
    count = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            count += 1
            cid = cand["candidate_id"]
            prof = cand.get("profile", {})
            signals = cand.get("redrob_signals", {})
            
            # Map by summary and name
            summary = prof.get("summary", "").strip()
            name = prof.get("anonymized_name", "").strip()
            if summary:
                summary_to_ids[summary].append(cid)
            if name:
                name_to_ids[name].append(cid)
                
            # Collect signals
            last_active = signals.get("last_active_date")
            if last_active:
                active_dates.append(last_active)
            response_rates.append(signals.get("recruiter_response_rate", 0))
            open_to_work_counts[signals.get("open_to_work_flag")] += 1
            willing_relocate_counts[signals.get("willing_to_relocate")] += 1
            
            if count >= 30000: # Scan 30K for twin analysis
                break
                
    # Check for twins
    twin_summaries = {s: ids for s, ids in summary_to_ids.items() if len(ids) > 1}
    twin_names = {n: ids for n, ids in name_to_ids.items() if len(ids) > 1}
    
    print(f"Scanned {count} candidates.")
    print(f"Found {len(twin_summaries)} twin summaries.")
    print(f"Found {len(twin_names)} twin names.")
    
    if twin_summaries:
        print("\nExamples of twin summaries:")
        for s, ids in list(twin_summaries.items())[:3]:
            print(f"  IDs: {ids}")
            print(f"  Summary: {s[:150]}...")
            
    # Print signal info
    active_dates.sort()
    print(f"\nLast active date range (for first 30K):")
    print(f"  Min: {active_dates[0]}")
    print(f"  Max: {active_dates[-1]}")
    # Let's count active dates year/month distribution
    active_months = Counter(d[:7] for d in active_dates)
    print("  Active months distribution:")
    for month, c in sorted(active_months.items()):
        print(f"    {month}: {c}")
        
    print(f"\nRecruiter response rate stats:")
    print(f"  Min: {min(response_rates)}")
    print(f"  Max: {max(response_rates)}")
    print(f"  Average: {sum(response_rates)/len(response_rates):.3f}")
    # response rate <= 0.1 count
    low_resp = sum(1 for r in response_rates if r <= 0.1)
    print(f"  Low response rate (<= 0.1): {low_resp} candidates ({low_resp/len(response_rates)*100:.1f}%)")
    
    print(f"\nOpen to work flag distribution:")
    for flag, c in open_to_work_counts.items():
        print(f"  {flag}: {c}")
        
    print(f"\nWilling to relocate distribution:")
    for flag, c in willing_relocate_counts.items():
        print(f"  {flag}: {c}")

if __name__ == "__main__":
    main()
