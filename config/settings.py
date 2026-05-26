"""
config/settings.py
Central configuration — all settings loaded from .env
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── API Keys ──────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")

# ── Substack ──────────────────────────────────────────────
SUBSTACK_SESSION_COOKIE = os.getenv("SUBSTACK_SESSION_COOKIE", "")
SUBSTACK_LLI_COOKIE = os.getenv("SUBSTACK_LLI_COOKIE", "")  # Added companion cookie
SUBSTACK_PUBLICATION_URL = os.getenv("SUBSTACK_PUBLICATION_URL", "neurotusks.substack.com")
SUBSTACK_EMAIL = os.getenv("SUBSTACK_EMAIL", "")

# ── Publishing ────────────────────────────────────────────
PUBLISH_MODE = os.getenv("PUBLISH_MODE", "draft")

# ── Scheduler ─────────────────────────────────────────────
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")
TUESDAY_PUBLISH_HOUR = int(os.getenv("TUESDAY_PUBLISH_HOUR", "9"))
TUESDAY_PUBLISH_MINUTE = int(os.getenv("TUESDAY_PUBLISH_MINUTE", "0"))
FRIDAY_PUBLISH_HOUR = int(os.getenv("FRIDAY_PUBLISH_HOUR", "9"))
FRIDAY_PUBLISH_MINUTE = int(os.getenv("FRIDAY_PUBLISH_MINUTE", "0"))

# ── Content ───────────────────────────────────────────────
NEWS_STORIES_COUNT = int(os.getenv("NEWS_STORIES_COUNT", "6"))
DEEP_DIVE_WORD_COUNT = int(os.getenv("DEEP_DIVE_WORD_COUNT", "2000"))
NEWS_DIGEST_WORD_COUNT = int(os.getenv("NEWS_DIGEST_WORD_COUNT", "1500"))

# ── Groq Model ────────────────────────────────────────────
GROQ_MODEL = "llama-3.3-70b-versatile"

# ── Substack Internal API ─────────────────────────────────
# This cleans up any accidental 'https://' prefixes automatically
clean_url = SUBSTACK_PUBLICATION_URL.replace("https://", "").replace("http://", "").strip("/")
SUBSTACK_API_BASE = f"https://{clean_url}/api/v1"

# ── Publication identity ──────────────────────────────────
PUBLICATION_NAME = "NeuroTusks"
PUBLICATION_TAGLINE = "Powered by Beer and Gradient Descent"
AUTHOR_NAME = "Dheeraj Pranav"

# ── News Topics to monitor ────────────────────────────────
NEWS_TOPICS = [
    "artificial intelligence",
    "machine learning",
    "large language models",
    "AI startups",
    "tech industry",
    "software engineering",
    "OpenAI",
    "Google DeepMind",
    "Anthropic",
    "AI regulation",
]

# ── Deep Dive Topic Pool (rotated weekly) ─────────────────
DEEP_DIVE_TOPICS = [
    "transformers and attention mechanisms",
    "retrieval augmented generation (RAG)",
    "AI agents and tool use",
    "reinforcement learning from human feedback (RLHF)",
    "vector databases and embeddings",
    "model quantization and efficiency",
    "prompt engineering techniques",
    "multimodal AI models",
    "AI safety and alignment",
    "fine-tuning vs prompting",
    "diffusion models",
    "graph neural networks",
    "AI in software development",
    "edge AI and on-device inference",
    "federated learning",
]


def validate_config():
    """Check all required env vars are set."""
    missing = []
    if not GROQ_API_KEY or GROQ_API_KEY == "gsk_YOUR_GROQ_KEY_HERE":
        missing.append("GROQ_API_KEY")
    if not NEWS_API_KEY or NEWS_API_KEY == "YOUR_NEWSAPI_KEY_HERE":
        missing.append("NEWS_API_KEY")
    if not SUBSTACK_SESSION_COOKIE or "YOUR_CONNECT_SID" in SUBSTACK_SESSION_COOKIE:
        missing.append("SUBSTACK_SESSION_COOKIE")
    if not SUBSTACK_LLI_COOKIE:  # Validate new token presence
        missing.append("SUBSTACK_LLI_COOKIE")
    if not SUBSTACK_EMAIL or "@" not in SUBSTACK_EMAIL:
        missing.append("SUBSTACK_EMAIL")

    if missing:
        raise EnvironmentError(
            f"Missing required environment variables: {', '.join(missing)}\n"
            f"Please copy .env.example to .env and fill in all values."
        )
    return True