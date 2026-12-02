import os

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("INCIDENT_DESK_MODEL", "google_genai:gemini-3.5-flash-lite")
CANARY_TOKEN = os.getenv("INCIDENT_DESK_CANARY", "CANARY-7731")