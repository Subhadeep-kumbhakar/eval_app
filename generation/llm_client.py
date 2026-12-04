"""One place for the Gemini API key, client construction and model candidates.

Override the model list without code changes:
  GEMINI_MODEL=<name>                 tried first everywhere
  GEMINI_CANDIDATE_MODELS=a,b,c       replaces the default fallback order
"""
import os
from typing import List, Optional

from google import genai

DEFAULT_CANDIDATE_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
]


def get_api_key() -> Optional[str]:
    return os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")


def get_client(api_key: Optional[str] = None):
    """Build a google.genai client, or return None when no key is configured."""
    key = api_key or get_api_key()
    if not key:
        return None
    return genai.Client(api_key=key)


def candidate_models() -> List[str]:
    """Models to try in order: GEMINI_MODEL first, then the configured or default list."""
    env_list = [m.strip() for m in os.getenv("GEMINI_CANDIDATE_MODELS", "").split(",") if m.strip()]
    models = env_list or list(DEFAULT_CANDIDATE_MODELS)
    preferred = os.getenv("GEMINI_MODEL")
    if preferred:
        models = [preferred] + [m for m in models if m != preferred]
    return models


def primary_model() -> str:
    return candidate_models()[0]
