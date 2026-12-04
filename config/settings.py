import os
from dotenv import load_dotenv

load_dotenv()

# Gemini model selection lives in generation/llm_client.py (GEMINI_MODEL, GEMINI_CANDIDATE_MODELS).

# --- Embedding Configuration ---
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# --- Chunking Configuration ---
CHUNK_SIZE = 800
CHUNK_OVERLAP = 200

# --- ChromaDB ---
CHROMA_PERSIST_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")

# The database URL lives in api/database.py (DATABASE_URL).

# --- Evaluation thresholds (similarity scores) ---
STRICTNESS_THRESHOLDS = {
    "easy": {
        "fill_blank_threshold": 60,
        "subjective_similarity_weight": 0.4,
        "subjective_llm_weight": 0.6,
        "partial_credit_floor": 0.3,
    },
    "medium": {
        "fill_blank_threshold": 75,
        "subjective_similarity_weight": 0.5,
        "subjective_llm_weight": 0.5,
        "partial_credit_floor": 0.15,
    },
    "hard": {
        "fill_blank_threshold": 85,
        "subjective_similarity_weight": 0.5,
        "subjective_llm_weight": 0.5,
        "partial_credit_floor": 0.0,
    },
}
