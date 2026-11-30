import os
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

load_dotenv()

# ─── MongoDB Configuration ───────────────────────────────────────────────────
MONGO_URI     = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "smart_parking_db")

# ─── Flask Configuration ──────────────────────────────────────────────────────
SECRET_KEY          = os.getenv("FLASK_SECRET_KEY", "smartparking2024")
DEBUG               = os.getenv("FLASK_DEBUG", "True").lower() == "true"
PORT                = int(os.getenv("FLASK_PORT", 5000))
UPLOAD_FOLDER       = os.getenv("UPLOAD_FOLDER", "static/uploads")
MAX_CONTENT_LENGTH  = int(os.getenv("MAX_CONTENT_LENGTH", 52428800))  # 50 MB

# ─── MongoDB Client (singleton) ───────────────────────────────────────────────
_client = None
_db     = None

def get_db():
    """Return the MongoDB database instance (lazy singleton)."""
    global _client, _db
    if _db is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        _db = _client[MONGO_DB_NAME]
    return _db

def test_connection():
    """Return True if MongoDB is reachable, False otherwise."""
    try:
        db = get_db()
        db.command("ping")
        return True
    except ConnectionFailure:
        return False
