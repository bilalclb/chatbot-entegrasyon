import logging
import numpy as np
import chromadb
from ollama import Client
from sqlalchemy.orm import Session
from config import settings
from models import Question

logger = logging.getLogger(__name__)

client = Client(host=settings.OLLAMA_HOST)

CHROMA_PATH = getattr(settings, "CHROMA_PATH", "./chroma")

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)


def _get_or_create_collection():
    try:
        return chroma_client.get_collection(name="questions")
    except Exception:
        return chroma_client.create_collection(
            name="questions",
            metadata={"hnsw:space": "cosine"}
        )

collection = _get_or_create_collection()


def get_embedding(text: str) -> np.ndarray:
    try:
        response = client.embeddings(model="bge-m3", prompt=text)
        emb = np.array(response.embedding, dtype=np.float32)
        norm = np.linalg.norm(emb)
        if norm == 0:
            return emb
        return emb / norm
    except Exception as e:
        logger.error(f"Embedding çıkarılamadı: {e}")
        raise RuntimeError(f"Embedding çıkarılamadı: {e}")


def log_chroma_collection():
    try:
        all_data = collection.get()
        total = len(all_data.get("ids", []))
        logger.info(f"📦 Chroma Koleksiyon Durumu - Toplam {total} kayıt")
        for idx, doc in zip(all_data.get("ids", []), all_data.get("documents", [])):
            logger.info(f"   {idx} → {doc}")
    except Exception as e:
        logger.error(f"Chroma koleksiyonu okunamadı: {e}")


def list_all_chroma_questions():
    try:
        all_data = collection.get()
        output = []
        for i, q in zip(all_data.get("ids", []), all_data.get("documents", [])):
            output.append({"id": i, "question": q})
        return {"count": len(output), "items": output}
    except Exception as e:
        logger.error(f"Chroma listesi alınamadı: {e}")
        return {"count": 0, "items": [], "error": str(e)}
    

def _get_existing_ids_set():
    try:
        all_data = collection.get()
        return set(all_data.get("ids", []))
    except Exception:
        return set()


def add_single_question_to_chroma(question_obj: Question):
    collection.add(
        documents=[question_obj.question],
        ids=[str(question_obj.id)],
        embeddings=[get_embedding(question_obj.question)]
    )
    logger.info(f"✅ Chroma'ya eklendi: {question_obj.id} – {question_obj.question}")


def sync_db_questions_to_chroma(db: Session) -> tuple[int, int]:
    existing_ids = _get_existing_ids_set()
    added = 0
    skipped = 0

    questions = db.query(Question).all()
    for q in questions:
        qid = str(q.id)
        if qid in existing_ids:
            skipped += 1
            continue
        try:
            add_single_question_to_chroma(q)
            added += 1
        except Exception as e:
            logger.error(f"Chroma ekleme hatası (id={qid}): {e}")

    log_chroma_collection()
    return added, skipped


def search_similar_questions(query: str, top_k: int = 3):
    query_emb = get_embedding(query)
    results = collection.query(
        query_embeddings=[query_emb],
        n_results=top_k
    )

    output = []
    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    dists = results.get("distances", [[]])[0] if "distances" in results else [None] * len(ids)

    for i in range(len(ids)):
        output.append({
            "id": ids[i],
            "question": docs[i],
            "distance": dists[i]
        })
    return output
