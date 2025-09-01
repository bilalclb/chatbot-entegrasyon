import logging
import numpy as np
from ollama import Client
from config import settings

logger = logging.getLogger(__name__)

client = Client(host=settings.OLLAMA_HOST)

def get_embedding(text: str, model: str = "bge-m3") -> np.ndarray:
    try:
        response = client.embeddings(model=model, prompt=text)
        emb = np.array(response.embedding, dtype=np.float32)
        norm = np.linalg.norm(emb)
        return emb if norm == 0 else emb / norm
    except Exception as e:
        logger.error(f"Embedding çıkarılamadı: {e}")
        raise RuntimeError(f"Embedding çıkarılamadı: {e}")

# Bu kod, Ollama API'sini (bge-m3) kullanarak metin için gömme (embedding) çıkarır.
# Gömme vektörünü normalize eder ve hata durumlarını ele alır.