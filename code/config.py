import os

# Default values
DEFAULT_MODEL = "gemini-1.5-flash"

# Data paths
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "dataset")
CLAIMS_CSV = os.path.join(DATA_DIR, "claims.csv")
SAMPLE_CLAIMS_CSV = os.path.join(DATA_DIR, "sample_claims.csv")
USER_HISTORY_CSV = os.path.join(DATA_DIR, "user_history.csv")
EVIDENCE_REQ_CSV = os.path.join(DATA_DIR, "evidence_requirements.csv")

OUTPUT_CSV = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output.csv")
