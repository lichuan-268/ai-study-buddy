import os
from dotenv import load_dotenv

load_dotenv()

MODEL_API_KEY = os.getenv("MODEL_API_KEY", "")
MODEL_API_BASE = os.getenv("MODEL_API_BASE", "")
CHAT_MODEL = os.getenv("CHAT_MODEL", "")
VISION_MODEL = os.getenv("VISION_MODEL", "")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "1024"))
DATABASE_URL = os.getenv("DATABASE_URL", "")
