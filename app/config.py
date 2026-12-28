import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", interpolate=False)
LOCAL = ROOT / ".local"
ACCOUNTS = LOCAL / "accounts.json"
MODEL_DIR = ROOT / "models/minilm"
MANIFEST = ROOT / "evaluation/corpus_enset/manifest.json"
API = "http://127.0.0.1:8000"
OLLAMA = "http://127.0.0.1:11434/api/chat"
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")
MODE = os.getenv("GENERATION_MODE", "ollama")
TTL = int(os.getenv("SESSION_MINUTES", "60")) * 60
MAX_BYTES = 8 * 1024 * 1024
if MODE not in ("ollama", "extractive") or not 60 <= TTL <= 86400:
    raise ValueError("Vérifiez GENERATION_MODE et SESSION_MINUTES dans .env.")
