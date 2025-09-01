import logging
from sqlalchemy.orm import Session
from models import Question
from services.chroma_service import add_document, log_status, collection

logger = logging.getLogger(__name__)

def _get_existing_ids_set():
    try:
        all_data = collection.get()
        return set(all_data.get("ids", []))
    except Exception:
        return set()

def sync_db_questions_to_chroma(db: Session) -> tuple[int, int]:
    existing_chroma_ids = _get_existing_ids_set()
    
    db_questions = db.query(Question).all()
    db_ids = set(str(q.id) for q in db_questions)
    
    added = 0
    deleted = 0
    
    for q in db_questions:
        qid = str(q.id)
        if qid not in existing_chroma_ids:
            try:
                add_document(qid, q.question)
                added += 1
                logger.info(f"Chroma'ya eklendi: {qid}")
            except Exception as e:
                logger.error(f"Chroma ekleme hatası (id={qid}): {e}")
    
    ids_to_delete = existing_chroma_ids - db_ids
    if ids_to_delete:
        try:
            collection.delete(ids=list(ids_to_delete))
            deleted = len(ids_to_delete)
            logger.info(f"Chroma'dan silindi: {ids_to_delete}")
        except Exception as e:
            logger.error(f"Chroma silme hatası: {e}")
    
    log_status()
    logger.info(f"Senkronizasyon tamamlandı. Eklenen: {added}, Silinen: {deleted}")
    return added, deleted


def force_full_sync(db: Session) -> int:
    try:
        all_data = collection.get()
        if all_data.get("ids"):
            collection.delete(ids=all_data["ids"])
            logger.info("Chroma tamamen temizlendi")
        
        questions = db.query(Question).all()
        for q in questions:
            add_document(str(q.id), q.question)
        
        logger.info(f"Force sync tamamlandı: {len(questions)} soru eklendi")
        return len(questions)
        
    except Exception as e:
        logger.error(f"Force sync hatası: {e}")
        return 0
    
# Bu kod, veritabanındaki soruları Chroma vektör veritabanıyla senkronize eder.
# Eksik olanları ekler ve veritabanında olmayanları siler.