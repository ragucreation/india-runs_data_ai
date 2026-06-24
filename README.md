# Redrob Hackathon: Intelligent Candidate Discovery & Ranking

This repository contains the candidate ranking pipeline for the Redrob Hackathon v4. 
The ranker finds the top 100 candidates for the **Senior AI Engineer - Founding Team** role at **Redrob AI**.

## Quick Start (Reproduction)

To generate the submission CSV (`team_antigravity.csv`) from the candidate pool (`candidates.jsonl`), run:

```bash
python rank.py --candidates ./candidates.jsonl --out ./team_antigravity.csv
```

### Constraints
- **Execution Time**: ~2 seconds (Limit: ≤ 5 minutes)
- **Memory**: < 20 MB RAM (Limit: ≤ 16 GB)
- **Dependencies**: Pure Python Standard Library (No external packages required)
- **Hardware**: CPU Only (GPU not required)
- **Network**: Completely offline

---

## Methodology

The pipeline follows a two-stage filter-and-rank approach:

1. **Honeypot Filtering**:
   Detects and eliminates invalid/impossible candidate profiles (forced to relevance tier 0) before ranking:
   - **Skills Anomaly**: Candidates with 3+ expert/advanced skills with 0 months of experience.
   - **Education Timeline Anomaly**: Candidates whose career history starts 5+ years before their university enrollment.
   - **Degree Timeline Anomaly**: Undergrad-only profiles with YOE exceeding their post-graduation years by more than 5 years.

2. **Multi-Factor Scoring & Ranking**:
   Scores valid candidates on a [0.0, 1.0] scale using:
   - **Title Relevance (30%)**: Prefers AI, ML, Data Science titles with/without Senior prefixes.
   - **Experience Match (15%)**: Optimal scoring for candidates in the 5–9 YOE range (ideal 6-8 YOE).
   - **Location & Relocation (15%)**: Noida/Pune preferred; other Tier-1 Indian cities accepted if willing to relocate.
   - **Career Quality (15%)**: Disqualifies consulting-only backgrounds (Infosys, Wipro, TCS, etc.) and penalizes frequent job-hoppers (avg tenure < 18 months).
   - **Skills Match (15%)**: Scores candidates based on core AI/ML skills (embeddings, retrieval, vector search, ranking, evaluation).
   - **Behavioral Signals (10%)**: Boosts active candidates (recent login, open-to-work flag, high response rates, fast response times).
