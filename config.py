import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

API_ID = int(os.getenv("API_ID", "0") or 0)
API_HASH = os.getenv("API_HASH", "") or ""
SESSION_NAME = os.getenv("SESSION_NAME", "mybot") or "mybot"
SESSION_STRING = os.getenv("SESSION_STRING", "") or ""

OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "") or ""

DATABASE_PATH = os.getenv("DATABASE_PATH", str(DATA_DIR / "userbot.db"))

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", str(LOGS_DIR / "userbot.log"))

ENABLE_AFK = os.getenv("ENABLE_AFK", "true").lower() == "true"
ENABLE_WELCOME = os.getenv("ENABLE_WELCOME", "true").lower() == "true"
ENABLE_AUTODELETE = os.getenv("ENABLE_AUTODELETE", "true").lower() == "true"
ENABLE_SCHEDULER = os.getenv("ENABLE_SCHEDULER", "true").lower() == "true"
ENABLE_ANTISPAM = os.getenv("ENABLE_ANTISPAM", "true").lower() == "true"
ENABLE_AI = os.getenv("ENABLE_AI", "false").lower() == "true"
ENABLE_TRANSLATOR = os.getenv("ENABLE_TRANSLATOR", "true").lower() == "true"

COMMAND_PREFIX = os.getenv("COMMAND_PREFIX", ".") or "."

AFK_DEFAULT_REASON = "I am currently AFK. Will reply soon."

ANTISPAM_MAX_MESSAGES = 7
ANTISPAM_TIME_WINDOW = 10
ANTISPAM_WARN_LIMIT = 3

AUTODELETE_DEFAULT = 3600

WELCOME_DEFAULT = "👋 Welcome {mention} to **{chat}**!"

TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")

# ─── Music download API (BabiesIQ / ArtistBots / any compatible) ───
# BabiesIQ:   MUSIC_API_URL=https://api.babiesiq.tech  + MUSIC_API_KEY
# ArtistBots: MUSIC_API_URL=https://api.artistbotsapi.bond + MUSIC_API_KEY
MUSIC_API_URL = (
    os.getenv("MUSIC_API_URL")
    or os.getenv("BASE_URL")
    or os.getenv("BABIESIQ_API_URL")
    or os.getenv("ARTISTBOTS_API_URL")
    or os.getenv("SHRUTI_API_URL")
    or "https://api.babiesiq.tech"
).rstrip("/")
MUSIC_API_KEY = (
    os.getenv("MUSIC_API_KEY")
    or os.getenv("API_KEY")
    or os.getenv("BABIESIQ_API_KEY")
    or os.getenv("ARTISTBOTS_KEY")
    or os.getenv("SHRUTI_API_KEY")
    or ""
)
# legacy aliases
SHRUTI_API_URL = os.getenv("SHRUTI_API_URL") or MUSIC_API_URL
SHRUTI_API_KEY = os.getenv("SHRUTI_API_KEY") or MUSIC_API_KEY
ENABLE_MUSIC_API = (os.getenv("ENABLE_API", "True") or "True").lower() in ("1", "true", "yes", "on")
STREAM_MODE = (os.getenv("STREAM_MODE", "False") or "False").lower() in ("1", "true", "yes", "on")
