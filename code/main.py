import os
import pandas as pd
import sys
import time

# Add the 'code' directory to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import (
    CLAIMS_CSV, 
    USER_HISTORY_CSV, 
    EVIDENCE_REQ_CSV, 
    OUTPUT_CSV, 
    DATA_DIR
)
from prompt_builder import build_system_prompt, build_user_prompt
from llm_client import analyze_claim

def main():
    print("Loading datasets...")
    try:
        claims_df = pd.read_csv(CLAIMS_CSV)
        history_df = pd.read_csv(USER_HISTORY_CSV)
        req_df = pd.read_csv(EVIDENCE_REQ_CSV)
    except FileNotFoundError as e:
        print(f"Error loading datasets: {e}")
        sys.exit(1)

    system_prompt = build_system_prompt()
    
    # Required output columns
    output_columns = [
        "user_id", "image_paths", "user_claim", "claim_object",
        "evidence_standard_met", "evidence_standard_met_reason",
        "risk_flags", "issue_type", "object_part", "claim_status",
        "claim_status_justification", "supporting_image_ids",
        "valid_image", "severity"
    ]
    
    results = []

    print(f"Processing {len(claims_df)} claims...")
    for idx, row in claims_df.iterrows():
        user_id = row['user_id']
        claim_object = row['claim_object']
        user_claim = row['user_claim']
        raw_image_paths = row['image_paths']
        
        # Parse image paths
        # Paths in CSV might be relative, e.g., 'images/test/case_001/img_1.jpg'
        # Convert to absolute path based on DATA_DIR parent or relative to CWD
        image_paths = []
        if pd.notna(raw_image_paths):
            for p in str(raw_image_paths).split(';'):
                p = p.strip()
                if p:
                    # Construct absolute path to the dataset
                    # Given it's "images/test/..." and DATA_DIR is ".../dataset"
                    abs_path = os.path.join(os.path.dirname(DATA_DIR), "dataset", p)
                    image_paths.append(abs_path)
                    
        # Look up user history
        user_history = history_df[history_df['user_id'] == user_id]
        history_row = user_history.iloc[0] if not user_history.empty else None
        
        # Build prompt
        user_prompt = build_user_prompt(claim_object, user_claim, history_row, req_df)
        
        print(f"[{idx+1}/{len(claims_df)}] Analyzing claim for {user_id}...")
        try:
            prediction = analyze_claim(system_prompt, user_prompt, image_paths)
            
            # Map prediction to row dict
            res_dict = {
                "user_id": user_id,
                "image_paths": raw_image_paths,
                "user_claim": user_claim,
                "claim_object": claim_object,
                "evidence_standard_met": str(prediction.evidence_standard_met).lower(),
                "evidence_standard_met_reason": prediction.evidence_standard_met_reason,
                "risk_flags": prediction.risk_flags,
                "issue_type": prediction.issue_type,
                "object_part": prediction.object_part,
                "claim_status": prediction.claim_status,
                "claim_status_justification": prediction.claim_status_justification,
                "supporting_image_ids": prediction.supporting_image_ids,
                "valid_image": str(prediction.valid_image).lower(),
                "severity": prediction.severity
            }
            results.append(res_dict)
            time.sleep(4)
            
        except Exception as e:
            print(f"Error processing {user_id}: {e}")
            # Fallback row on error
            res_dict = {
                "user_id": user_id, "image_paths": raw_image_paths, "user_claim": user_claim, "claim_object": claim_object,
                "evidence_standard_met": "false", "evidence_standard_met_reason": f"Error: {e}",
                "risk_flags": "manual_review_required", "issue_type": "unknown", "object_part": "unknown",
                "claim_status": "not_enough_information", "claim_status_justification": "API Error",
                "supporting_image_ids": "none", "valid_image": "false", "severity": "unknown"
            }
            results.append(res_dict)

    print(f"Writing outputs to {OUTPUT_CSV}")
    out_df = pd.DataFrame(results, columns=output_columns)
    out_df.to_csv(OUTPUT_CSV, index=False)
    print("Done!")

if __name__ == "__main__":
    main()
