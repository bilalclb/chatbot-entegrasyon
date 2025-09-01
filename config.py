from pathlib import Path
from pydantic_settings import BaseSettings
import logging
from typing import List

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Statik yapılandırmalar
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

# Environment tabanlı ayarlar
class Settings(BaseSettings):
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    DATABASE_URL: str
    OLLAMA_HOST: str
    OLLAMA_MODEL: str = "llama3.2:3b"
    OPENAI_API_KEY: str

    LOG_LEVEL: str = "INFO"
    LOG_FILE: str
    SECRET_KEY: str
    ALLOWED_HOSTS: str

    CHROMA_HOST: str
    CHROMA_PORT: int

    postgres_user: str
    postgres_password: str
    postgres_db: str

    DUPLICATE_DISTANCE_THRESHOLD: float = 0.3
    QUESTIONS_FILE: Path = Path("data/questions.json")

    FASTAPI_PORT: int

    class Config:
        env_file = "/opt/sohbet-botu/.env"
        extra = "forbid"

# Config yükleme
try:
    settings = Settings()
    logger.info("✅ Config dosyası yüklendi. Environment değişkenleri başarıyla alındı.")
except Exception as e:
    logger.error("❌ Config dosyası yüklenemedi! Eksik veya hatalı environment değişkeni.")
    raise e


# Bu kod, uygulamanın tüm yapılandırmalarını ve environment değişkenlerini yönetiyor.
# Veritabanı, AI servisleri, loglama ve CORS gibi ayarlar burada tanımlı.
# ".env" dosyasından config yüklenir, eksik veya hatalıysa uygulama başlamaz.
# Yani uygulamanın hangi ortamda çalışacağını ve hangi ayarları kullanacağını belirleyen merkezî noktadır.