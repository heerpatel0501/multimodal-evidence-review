import os
from google import genai
from google.genai import types
from pydantic import BaseModel
from typing import Literal
import mimetypes
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from config import DEFAULT_MODEL

class ClaimPrediction(BaseModel):
    evidence_standard_met: bool
    evidence_standard_met_reason: str
    risk_flags: str
    issue_type: str
    object_part: str
    claim_status: Literal["supported", "contradicted", "not_enough_information"]
    claim_status_justification: str
    supporting_image_ids: str
    valid_image: bool
    severity: Literal["none", "low", "medium", "high", "unknown"]

def analyze_claim(system_prompt: str, user_prompt: str, image_paths: list[str]) -> ClaimPrediction:
    """
    Calls the Gemini API to analyze a claim based on prompts and images.
    """
    print("DEBUG KEY EXISTS:", os.getenv("GEMINI_API_KEY") is not None)

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY")) # Requires GEMINI_API_KEY environment variable
    
    contents = [user_prompt]
    
    import io
    from PIL import Image
    for img_path in image_paths:
        if not os.path.exists(img_path):
            print(f"Warning: Image not found {img_path}")
            continue
            
        with Image.open(img_path) as img:
            if img.mode != "RGB":
                img = img.convert("RGB")
            # Resize image to save tokens and prevent rate limit exhaustion
            img.thumbnail((512, 512))
            img_byte_arr = io.BytesIO()
            img.save(img_byte_arr, format="JPEG")
            image_bytes = img_byte_arr.getvalue()
            mime_type = "image/jpeg"
            
        contents.append(
            types.Part.from_bytes(
                data=image_bytes,
                mime_type=mime_type,
            )
        )
        
    import time
    import re
    max_retries = 2
    models_to_try = ["gemini-2.5-flash-lite", "gemini-flash-lite-latest", "gemini-2.0-flash-lite-001", "gemini-2.5-flash"]
    
    for attempt in range(max_retries):
        model_name = models_to_try[attempt % len(models_to_try)]
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=ClaimPrediction,
                    temperature=0.0,
                ),
            )
            return response.parsed
        except Exception as e:
            err_str = str(e)
            if attempt < max_retries - 1:
                wait_time = 3.0
                print(f"API Error on {model_name}. Retrying in {wait_time:.1f}s... (Attempt {attempt+1}/{max_retries})")
                time.sleep(wait_time)
            else:
                print(f"All retries failed. Using safe fallback prediction. Error: {err_str}")
                return ClaimPrediction(
                    evidence_standard_met=False,
                    evidence_standard_met_reason="API unavailable to verify standard",
                    risk_flags="manual_review_required",
                    issue_type="unknown",
                    object_part="unknown",
                    claim_status="not_enough_information",
                    claim_status_justification="API was completely unreachable due to rate limits or outage.",
                    supporting_image_ids="none",
                    valid_image=False,
                    severity="unknown"
                )
