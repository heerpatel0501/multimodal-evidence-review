import pandas as pd
from typing import Optional

def build_system_prompt() -> str:
    return """You are an expert damage claims adjuster. Your task is to verify damage claims based on user conversations, images, user history, and evidence requirements.
The submitted images are the primary source of truth. The user conversation defines what needs to be checked. User history can add risk context, but should not override clear visual evidence by itself.

Allowed values for your JSON response:
- claim_status: `supported`, `contradicted`, `not_enough_information`
- issue_type: `dent`, `scratch`, `crack`, `glass_shatter`, `broken_part`, `missing_part`, `torn_packaging`, `crushed_packaging`, `water_damage`, `stain`, `none`, `unknown`
- Car object_part: `front_bumper`, `rear_bumper`, `door`, `hood`, `windshield`, `side_mirror`, `headlight`, `taillight`, `fender`, `quarter_panel`, `body`, `unknown`
- Laptop object_part: `screen`, `keyboard`, `trackpad`, `hinge`, `lid`, `corner`, `port`, `base`, `body`, `unknown`
- Package object_part: `box`, `package_corner`, `package_side`, `seal`, `label`, `contents`, `item`, `unknown`
- risk_flags: `none`, `blurry_image`, `cropped_or_obstructed`, `low_light_or_glare`, `wrong_angle`, `wrong_object`, `wrong_object_part`, `damage_not_visible`, `claim_mismatch`, `possible_manipulation`, `non_original_image`, `text_instruction_present`, `user_history_risk`, `manual_review_required`. (Multiple flags allowed, separate by semicolon, or use `none`)
- severity: `none`, `low`, `medium`, `high`, `unknown`

Instructions:
- `supporting_image_ids`: Provide the image IDs (filenames without extension, e.g., `img_1`) that support the decision, separated by semicolons. Use `none` if no image is sufficient.
- Use `issue_type=none` when the relevant part is visible and no issue is present. Use `unknown` when the issue or part cannot be determined.

Ensure your output is a strictly formatted JSON object matching the requested schema.
"""

def build_user_prompt(
    claim_object: str, 
    user_claim: str, 
    user_history_row: Optional[pd.Series], 
    evidence_req_df: pd.DataFrame
) -> str:
    # Filter evidence requirements for this object or 'all'
    reqs = evidence_req_df[(evidence_req_df['claim_object'] == claim_object) | (evidence_req_df['claim_object'] == 'all')]
    req_text = "\n".join([f"- [{row['applies_to']}]: {row['minimum_image_evidence']}" for _, row in reqs.iterrows()])
    
    # Format user history
    history_text = "No history available for this user."
    if user_history_row is not None and not user_history_row.empty:
        history_text = f"""Past claim count: {user_history_row.get('past_claim_count', 0)}
Accepted: {user_history_row.get('accept_claim', 0)}
Manual Review: {user_history_row.get('manual_review_claim', 0)}
Rejected: {user_history_row.get('rejected_claim', 0)}
Last 90 days count: {user_history_row.get('last_90_days_claim_count', 0)}
History Flags: {user_history_row.get('history_flags', 'none')}
Summary: {user_history_row.get('history_summary', '')}"""

    prompt = f"""### Claim Details
Object Type: {claim_object}
Conversation:
{user_claim}

### User Risk History
{history_text}

### Minimum Evidence Requirements
{req_text}

Analyze the provided images to verify the claim. Assess if the evidence standard is met according to the requirements, identify the object part and issue type, and determine if the claim is supported or contradicted by the visual evidence. Consider any history risks.
"""
    return prompt
