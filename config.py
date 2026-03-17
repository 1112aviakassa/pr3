import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# --- Telegram Bot Settings ---
# Main Bot Token from @BotFather
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# --- Security & Access Control ---
# List of Telegram User IDs that are allowed to use this bot.
# Example format in .env: ALLOWED_USERS=123456789,987654321
allowed_users_raw = os.getenv("ALLOWED_USERS", "")
ALLOWED_USERS = []
if allowed_users_raw:
    try:
        ALLOWED_USERS = [int(uid.strip()) for uid in allowed_users_raw.split(",") if uid.strip()]
    except ValueError:
        print("WARNING: Invalid ALLOWED_USERS format in .env. Must be comma-separated integers.")

# --- Storage Settings ---
# Telegram Channel ID (or username) where original tickets will be forwarded.
storage_id_raw = os.getenv("STORAGE_CHANNEL_ID", "0")
if storage_id_raw and storage_id_raw.strip():
    try:
        STORAGE_CHANNEL_ID = int(storage_id_raw)
    except ValueError:
        STORAGE_CHANNEL_ID = 0
else:
    STORAGE_CHANNEL_ID = 0

# --- AI API Keys ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# --- Paths & Directories ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
TEMP_DIR = os.path.join(BASE_DIR, "temp")
SAVED_TICKETS_DIR = os.path.join(BASE_DIR, "saved_tickets")

# Ensure directories exist
os.makedirs(TEMP_DIR, exist_ok=True)
os.makedirs(SAVED_TICKETS_DIR, exist_ok=True)
