"""Configuration loader from .env file."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# TickTick OAuth
TICKTICK_CLIENT_ID = os.getenv("TICKTICK_CLIENT_ID")
TICKTICK_CLIENT_SECRET = os.getenv("TICKTICK_CLIENT_SECRET")
TICKTICK_REDIRECT_URI = os.getenv("TICKTICK_REDIRECT_URI", "http://localhost:8000/auth/callback")
TICKTICK_TOKEN_FILE = Path(__file__).parent / os.getenv("TICKTICK_TOKEN_FILE", ".ticktick_token.json")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# OAuth Server
OAUTH_SERVER_PORT = int(os.getenv("OAUTH_SERVER_PORT", "8000"))

# Validate required config
required = ["TICKTICK_CLIENT_ID", "TICKTICK_CLIENT_SECRET", "OPENAI_API_KEY"]
for key in required:
    if not getattr(__import__(__name__), key):
        raise ValueError(f"Missing required config: {key}")
