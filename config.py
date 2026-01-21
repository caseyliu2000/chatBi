"""Configuration management for ChatBI system."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"
CHROMA_DB_DIR = PROJECT_ROOT / "chroma_db"

# LLM Configuration (supports multiple providers via LiteLLM)
# Model format: "provider/model-name" e.g., "gemini/gemini-1.5-pro", "gpt-4o"
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o")

# API Keys (LiteLLM will auto-detect based on model prefix)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Embedding configuration
# For RAG embeddings (currently using OpenAI, requires OPENAI_API_KEY)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

# Validate required configuration
def validate_config():
    """Validate that all required configuration is present."""
    model = LLM_MODEL.lower()
    
    # Check API key based on model provider
    if model.startswith("gemini/"):
        if not GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY not found. Please set it in .env file.\n"
                "You're using a Gemini model, so GEMINI_API_KEY is required."
            )
    elif not model.startswith(("gemini/", "claude", "anthropic/")):
        # Default to OpenAI
        if not OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY not found. Please set it in .env file.\n"
                "Copy .env.example to .env and add your API key."
            )
    
    # Check embedding API key (currently requires OpenAI)
    if not OPENAI_API_KEY and not GEMINI_API_KEY:
        raise ValueError(
            "No API key found. Please set OPENAI_API_KEY or GEMINI_API_KEY in .env file."
        )
    
    return True


def get_embedding_api_key():
    """Get API key for embeddings (prefers OpenAI if available)."""
    return OPENAI_API_KEY or GEMINI_API_KEY
