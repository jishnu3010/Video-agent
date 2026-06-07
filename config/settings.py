import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()

# Project root path
BASE_DIR = Path(__file__).resolve().parent.parent

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
ASSEMBLYAI_API_KEY = os.getenv("ASSEMBLYAI_API_KEY", "")

# Operational Defaults
DEFAULT_LLM_PROVIDER = os.getenv("DEFAULT_LLM_PROVIDER", "gemini").lower()
DEFAULT_IMAGE_PROVIDER = os.getenv("DEFAULT_IMAGE_PROVIDER", "local").lower()
DEFAULT_TTS_PROVIDER = os.getenv("DEFAULT_TTS_PROVIDER", "edge").lower()
DEFAULT_VOICE_NAME = os.getenv("DEFAULT_VOICE_NAME", "en-US-GuyNeural")

# Directory Definitions
CACHE_DIR = BASE_DIR / os.getenv("CACHE_DIR", "cache")
OUTPUT_DIR = BASE_DIR / os.getenv("OUTPUT_DIR", "output")
LOG_DIR = BASE_DIR / os.getenv("LOG_DIR", "logs")
ASSETS_DIR = BASE_DIR / os.getenv("ASSETS_DIR", "assets")
TEMPLATES_DIR = BASE_DIR / "templates"

# Create directories if they do not exist
for directory in [CACHE_DIR, OUTPUT_DIR, LOG_DIR, ASSETS_DIR, TEMPLATES_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

def update_keys(gemini_key=None, openai_key=None, groq_key=None, elevenlabs_key=None, assemblyai_key=None):
    """Dynamically update keys in memory during Streamlit execution."""
    global GEMINI_API_KEY, OPENAI_API_KEY, GROQ_API_KEY, ELEVENLABS_API_KEY, ASSEMBLYAI_API_KEY
    if gemini_key is not None:
        GEMINI_API_KEY = gemini_key
    if openai_key is not None:
        OPENAI_API_KEY = openai_key
    if groq_key is not None:
        GROQ_API_KEY = groq_key
    if elevenlabs_key is not None:
        ELEVENLABS_API_KEY = elevenlabs_key
    if assemblyai_key is not None:
        ASSEMBLYAI_API_KEY = assemblyai_key
