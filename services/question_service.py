from sqlalchemy.orm import Session
from models import Question
from services.chroma_service import search_documents, add_document
from services.storage_service import save_question_to_json
from fastapi import HTTPException
import logging
from config import settings

logger = logging.getLogger(__name__)

DUPLICATE_DISTANCE_THRESHOLD = settings.DUPLICATE_DISTANCE_THRESHOLD

def add_question_to_db(db: Session, question_data):
    candidates = search_documents(question_data.question, top_k=1)
    if candidates:
        top = candidates[0]
        if top["distance"] is not None and top["distance"] <= DUPLICATE_DISTANCE_THRESHOLD:
            raise HTTPException(
                status_code=409,
                detail=f"Benzer bir soru zaten var: '{top['question']}' (distance: {top['distance']:.4f})"
            )

    new_question = Question(
        question=question_data.question,
        answer=question_data.answer,
        keywords=question_data.keywords,
        category=question_data.category
    )

    db.add(new_question)
    db.commit()
    db.refresh(new_question)

    add_document(str(new_question.id), new_question.question)
    save_question_to_json(new_question)

    logger.info(f"[Service] Yeni soru eklendi: {new_question.question}")
    return new_question

# Bu kod, yeni soruları veritabanına eklerken benzerlik kontrolü yapar.
# Ayrıca, soruları Chroma'ya ve JSON dosyasına kaydeder.