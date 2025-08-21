from pathlib import Path
from pydantic_settings import BaseSettings
import logging
from typing import List

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

TEMPLATES = {
    "form": "form.html",
    "error": "error.html",
    "success": "success.html"
}

ALLOWED_ORIGINS: List[str] = ["*"]
ALLOWED_METHODS: List[str] = ["*"]
ALLOWED_HEADERS: List[str] = ["*"]
BASE_DIR = Path(__file__).parent
TEMPLATES_DIR = BASE_DIR / "templates"
CHROMA_PATH = Path("./chroma")
CHROMA_COLLECTION_NAME = "questions"
CHROMA_COLLECTION_METADATA = {"hnsw:space": "cosine"}

class Settings(BaseSettings):
    DATABASE_URL: str
    OLLAMA_HOST: str
    QUESTIONS_FILE: Path
    OPENAI_API_KEY: str
    postgres_user: str
    postgres_password: str
    postgres_db: str
    DUPLICATE_DISTANCE_THRESHOLD: float = 0.3
    QUESTIONS_FILE: Path = Path("data/questions.json")

    class Config:
        env_file = ".env"
        extra = "forbid"


try:
    settings = Settings()
    logger.info("✅ Config dosyası yüklendi. Environment değişkenleri başarıyla alındı.")
except Exception as e:
    logger.error("❌ Config dosyası yüklenemedi! Eksik veya hatalı environment değişkeni.")
    raise e
