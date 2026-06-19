import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

# Project Root Directory
ROOT_DIR = Path(__file__).resolve().parent.parent

# Gemini API configuration
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# Model definitions
CLASSIFICATION_MODEL = "gemini-2.5-flash"
GENERATION_MODEL = "gemini-2.5-flash"
EMBEDDING_MODEL = "text-embedding-004"

# RAG & Database Configuration
CHROMA_DB_DIR = str(ROOT_DIR / "chroma_db")
COLLECTION_NAME = "support_kb"
CHUNK_SIZE = 400
CHUNK_OVERLAP = 40

# Escalation Configuration
# Standard retrieval confidence threshold
RETRIEVAL_CONFIDENCE_THRESHOLD = 0.45

# Persona classifications
PERSONAS = {
    "Technical Expert": "Technical Expert",
    "Frustrated User": "Frustrated User",
    "Business Executive": "Business Executive"
}

def validate_environment():
    """Validates that key environment variables are set."""
    if not GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is not set. Please add it to your .env file or environment variables."
        )
