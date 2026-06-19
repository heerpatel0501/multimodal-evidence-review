import os
import sys
import uuid
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

# Add the 'code' directory to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import (
    USER_HISTORY_CSV, 
    EVIDENCE_REQ_CSV,
    DATA_DIR
)
from prompt_builder import build_system_prompt, build_user_prompt
from llm_client import analyze_claim

app = FastAPI(title="Multi-Modal Evidence Review Web App")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pre-load datasets
try:
    history_df = pd.read_csv(USER_HISTORY_CSV)
    req_df = pd.read_csv(EVIDENCE_REQ_CSV)
except Exception as e:
    print(f"Warning: Could not load datasets: {e}")
    history_df = pd.DataFrame()
    req_df = pd.DataFrame()

system_prompt = build_system_prompt()

def cleanup_files(paths):
    """Deletes temporary files after processing."""
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception as e:
            print(f"Error cleaning up file {p}: {e}")

@app.post("/api/analyze")
async def analyze_api(
    background_tasks: BackgroundTasks,
    claim_object: str = Form(...),
    user_claim: str = Form(...),
    user_id: str = Form("user_001"),
    files: list[UploadFile] = File(...)
):
    temp_dir = os.path.join(os.path.dirname(__file__), "temp_uploads")
    os.makedirs(temp_dir, exist_ok=True)
    
    image_paths = []
    for file in files:
        unique_name = f"{uuid.uuid4()}_{file.filename}"
        path = os.path.join(temp_dir, unique_name)
        with open(path, "wb") as f:
            f.write(await file.read())
        image_paths.append(path)
        
    user_history = history_df[history_df['user_id'] == user_id] if not history_df.empty else pd.DataFrame()
    history_row = user_history.iloc[0] if not user_history.empty else None
    
    user_prompt = build_user_prompt(claim_object, user_claim, history_row, req_df)
    
    try:
        prediction = analyze_claim(system_prompt, user_prompt, image_paths)
        result = prediction.dict()
    except Exception as e:
        result = {"error": str(e)}
        
    background_tasks.add_task(cleanup_files, image_paths)
    return result

# Serve static files for the frontend
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def serve_frontend():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Frontend not found"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
