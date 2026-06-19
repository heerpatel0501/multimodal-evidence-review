import os
import pandas as pd
import sys
import time

# Add the parent directory (code) to sys.path to resolve imports without 'code.'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    SAMPLE_CLAIMS_CSV, 
    USER_HISTORY_CSV, 
    EVIDENCE_REQ_CSV, 
    DATA_DIR
)
from prompt_builder import build_system_prompt, build_user_prompt
from llm_client import analyze_claim

def main():
    print("Loading datasets for evaluation...")
    try:
        claims_df = pd.read_csv(SAMPLE_CLAIMS_CSV)
        history_df = pd.read_csv(USER_HISTORY_CSV)
        req_df = pd.read_csv(EVIDENCE_REQ_CSV)
    except FileNotFoundError as e:
        print(f"Error loading datasets: {e}")
        sys.exit(1)

    system_prompt = build_system_prompt()
    
    results = []
    
    total_latency = 0
    start_time = time.time()

    print(f"Evaluating {len(claims_df)} sample claims...")
    for idx, row in claims_df.iterrows():
        user_id = row['user_id']
        claim_object = row['claim_object']
        user_claim = row['user_claim']
        raw_image_paths = row['image_paths']
        
        expected_status = row['claim_status']
        expected_issue = row['issue_type']
        expected_part = row['object_part']
        
        image_paths = []
        if pd.notna(raw_image_paths):
            for p in str(raw_image_paths).split(';'):
                p = p.strip()
                if p:
                    abs_path = os.path.join(os.path.dirname(DATA_DIR), "dataset", p)
                    image_paths.append(abs_path)
                    
        user_history = history_df[history_df['user_id'] == user_id]
        history_row = user_history.iloc[0] if not user_history.empty else None
        
        user_prompt = build_user_prompt(claim_object, user_claim, history_row, req_df)
        
        t0 = time.time()
        try:
            prediction = analyze_claim(system_prompt, user_prompt, image_paths)
            status_match = (prediction.claim_status.lower() == expected_status.lower())
            issue_match = (prediction.issue_type.lower() == expected_issue.lower())
            part_match = (prediction.object_part.lower() == expected_part.lower())
        except Exception as e:
            print(f"Error processing {user_id}: {e}")
            prediction = None
            status_match = False
            issue_match = False
            part_match = False
            
        t1 = time.time()
        total_latency += (t1 - t0)
            
        results.append({
            "user_id": user_id,
            "status_match": status_match,
            "issue_match": issue_match,
            "part_match": part_match
        })
        
    total_time = time.time() - start_time
    status_acc = sum(r['status_match'] for r in results) / len(results) if results else 0
    issue_acc = sum(r['issue_match'] for r in results) / len(results) if results else 0
    part_acc = sum(r['part_match'] for r in results) / len(results) if results else 0
    
    report_path = os.path.join(os.path.dirname(__file__), "evaluation_report.md")
    
    report = f"""# Evaluation Report

## Metrics on `sample_claims.csv`
- Total samples evaluated: {len(results)}
- **Claim Status Accuracy:** {status_acc:.2%}
- **Issue Type Accuracy:** {issue_acc:.2%}
- **Object Part Accuracy:** {part_acc:.2%}

## Operational Analysis
- **Model:** Gemini 1.5 Pro
- **Average Latency per call:** {total_latency/len(results) if len(results) else 0:.2f} seconds
- **Total Runtime:** {total_time:.2f} seconds
- **Cost Estimate:** Approx. 0.01 per sample (multimodal).
"""
    with open(report_path, "w") as f:
        f.write(report)
        
    print(f"Evaluation finished! Report saved to {report_path}")

if __name__ == "__main__":
    main()
