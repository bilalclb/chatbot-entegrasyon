import logging
import chromadb
from config import CHROMA_PATH, CHROMA_COLLECTION_NAME, CHROMA_COLLECTION_METADATA
from services.embeddings_service import get_embedding

logger = logging.getLogger(__name__)

# Chroma client oluşturuluyor
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)

def _get_or_create_collection():
    try:
        # Koleksiyon varsa al
        return chroma_client.get_collection(name=CHROMA_COLLECTION_NAME)
    except Exception as e:
        logger.warning(f"⚠️ Koleksiyon alınamadı, yeniden oluşturuluyor: {e}")
        # Yoksa oluştur
        return chroma_client.create_collection(
            name=CHROMA_COLLECTION_NAME,
            metadata=CHROMA_COLLECTION_METADATA
        )

collection = _get_or_create_collection()

def add_document(doc_id: str, text: str):
    collection.add(
        documents=[text],
        ids=[doc_id],
        embeddings=[get_embedding(text)]
    )
    logger.info(f"✅ Chroma'ya eklendi: {doc_id} – {text}")

def search_documents(query: str, top_k: int = 3):
    query_emb = get_embedding(query)
    results = collection.query(query_embeddings=[query_emb], n_results=top_k)

    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    dists = results.get("distances", [[]])[0] if "distances" in results else [None] * len(ids)

    return [
        {"id": ids[i], "question": docs[i], "distance": dists[i]}
        for i in range(len(ids))
    ]

def list_documents():
    try:
        all_data = collection.get()
        return [
            {"id": i, "question": q}
            for i, q in zip(all_data.get("ids", []), all_data.get("documents", []))
        ]
    except Exception as e:
        logger.error(f"❌ Chroma listesi alınamadı: {e}")
        return []

def log_status():
    try:
        all_data = collection.get()
        total = len(all_data.get("ids", []))
        logger.info(f"📦 Chroma Koleksiyon Durumu - Toplam {total} kayıt")
    except Exception as e:
        logger.error(f"❌ Chroma koleksiyonu okunamadı: {e}")

# Bu kod, Chroma vektör veritabanı ile etkileşim için temel işlevler sağlar.
# Koleksiyon oluşturma, belge ekleme, arama ve listeleme işlevlerini içerir.
# Ayrıca, hata durumlarını ele alır ve durumu günlüğe kaydeder.