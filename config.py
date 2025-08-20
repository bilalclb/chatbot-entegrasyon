from pathlib import Path
from pydantic_settings import BaseSettings
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class Settings(BaseSettings):
    DATABASE_URL: str
    OLLAMA_HOST: str
    QUESTIONS_FILE: Path
    OPENAI_API_KEY: str
    postgres_user: str
    postgres_password: str
    postgres_db: str

    class Config:
        env_file = ".env"
        extra = "forbid"


try:
    settings = Settings()
    logger.info("✅ Config dosyası yüklendi. Environment değişkenleri başarıyla alındı.")
except Exception as e:
    logger.error("❌ Config dosyası yüklenemedi! Eksik veya hatalı environment değişkeni.")
    raise e
