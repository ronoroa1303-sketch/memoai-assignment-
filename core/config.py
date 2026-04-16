import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(override=True)


# Base directories
BASE_DIR = Path(__file__).parent.parent
OUTPUT_DIR = BASE_DIR / "output"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

# API Keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Models configuration
FAST_MODELS = [
    "gemini-2.0-flash",  
    "gemini-2.0-flash-lite"
]

HIGH_QUALITY_MODELS = [
    "gemini-2.5-flash",    
    "gemini-2.0-flash"
]

# Keep STT on Groq as requested
STT_MODEL = "whisper-large-v3"
