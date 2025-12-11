"""
AURA Configuration Management
Agentic User-Reflection Reasoning Assistant
Handles environment variables and application settings
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ============================================================================
# PATHS
# ============================================================================

BASE_DIR = Path(__file__).parent
MODULES_DIR = BASE_DIR / "modules"

# ============================================================================
# API KEYS (Optional - can be set in UI)
# ============================================================================

NEWSAPI_KEY = os.getenv('NEWSAPI_KEY', '')
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN', '')

# ============================================================================
# MODEL CONFIGURATION (All parameters defined locally)
# ============================================================================

# Model names (sent to Colab API)
MODEL_NAMES = {
    'reflection': 'mistralai/Mistral-7B-Instruct-v0.2',
    'finetuned': 'Manoghn/voicecraft-mistral-7b'
}

# Generation parameters for different tasks
GENERATION_PARAMS = {
    'questions': {
        'model_id': 'reflection',
        'max_tokens': 800,
        'temperature': 0.7,
        'top_p': 0.9
    },
    'followups': {
        'model_id': 'reflection',
        'max_tokens': 400,
        'temperature': 0.7,
        'top_p': 0.9
    },
    'draft': {
        'model_id': 'finetuned',
        'max_tokens': 350,
        'temperature': 0.8,
        'top_p': 0.92
    },
    'refinement': {
        'model_id': 'finetuned',
        'max_tokens': 350,
        'temperature': 0.75,
        'top_p': 0.9
    }
}

# ============================================================================
# COLAB API CONFIGURATION
# ============================================================================

USE_COLAB_API = os.getenv('USE_COLAB_API', 'true').lower() == 'true'
COLAB_API_URL = os.getenv('COLAB_API_URL', '')  # Set to your ngrok URL

# ============================================================================
# SERVER SETTINGS
# ============================================================================

HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', 7860))
SHARE = os.getenv('SHARE', 'false').lower() == 'true'

# ============================================================================
# POST TYPES
# ============================================================================

POST_TYPES = [
    "AI Trend / News",
    "Career Learning",
    "Project Update",
    "Personal Insight"
]

# ============================================================================
# POST TYPE THEMES (UI Configuration)
# ============================================================================

POST_TYPE_THEMES = {
    "AI Trend / News": {
        "bg_color": "#000000",
        "text_color": "#FFFFFF",
        "icon": "📰",
        "placeholder": "⚠️ Ensure API keys are updated in Settings before entering the topic"
    },
    "Career Learning": {
        "bg_color": "#1e3a8a",
        "text_color": "#FFFFFF",
        "icon": "🎓",
        "placeholder": "Paste the URL of the article or resource you learned from"
    },
    "Project Update": {
        "bg_color": "#001a00",
        "text_color": "#00ff00",
        "icon": "🚀",
        "placeholder": "⚠️ Ensure GitHub token is updated in Settings before pasting the GitHub URL"
    },
    "Personal Insight": {
        "bg_color": "#78350f",
        "text_color": "#FFFFFF",
        "icon": "💭",
        "placeholder": "Share your personal thoughts, experiences, or reflections"
    }
}

# ============================================================================
# LOGGING (Optional for future)
# ============================================================================

LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('LOG_FILE', None)

# ============================================================================
# STARTUP MESSAGE
# ============================================================================

if __name__ == "__main__":
    print("="*70)
    print("✨ AURA Configuration")
    print("="*70)
    print(f"📍 Base directory: {BASE_DIR}")
    print(f"🤖 Models: {list(MODEL_NAMES.values())}")
    print(f"🌐 Server: {HOST}:{PORT}")
    print(f"🔗 Colab API: {'Enabled ✅' if USE_COLAB_API else 'Disabled'}")
    if USE_COLAB_API and COLAB_API_URL:
        print(f"   URL: {COLAB_API_URL}")
    elif USE_COLAB_API and not COLAB_API_URL:
        print(f"   ⚠️  COLAB_API_URL not set in .env!")
    print(f"🔑 NewsAPI: {'Configured ✅' if NEWSAPI_KEY else 'Not set ⚠️'}")
    print(f"🔑 GitHub: {'Configured ✅' if GITHUB_TOKEN else 'Not set ⚠️'}")
    print("="*70)
else:
    print("✅ AURA Configuration loaded")