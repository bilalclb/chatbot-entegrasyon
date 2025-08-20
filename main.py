import logging_config
from fastapi import FastAPI, HTTPException, Request, Query, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from database import engine, SessionLocal
from models import Base, Question
from routes.home import router as home_router
from routes.questions import router as questions_router
import logging
from sqlalchemy.orm import Session

from utils.embeddings import (
    search_similar_questions,
    sync_db_questions_to_chroma,
    list_all_chroma_questions,
)

logger = logging.getLogger(__name__)

app = FastAPI()
app.include_router(home_router)
Base.metadata.create_all(bind=engine)
app.include_router(questions_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def load_questions_on_startup():
    logger.info("📥 Veritabanındaki sorular ChromaDB ile senkronize ediliyor...")
    db: Session = SessionLocal()
    try:
        added, skipped = sync_db_questions_to_chroma(db)
        logger.info(f"✅ Chroma senkronu tamamlandı. Eklendi: {added}, Zaten vardı: {skipped}")
    except Exception as e:
        logger.error(f"❌ Chroma senkron hatası: {e}")
    finally:
        db.close()


@app.get("/search")
def search(q: str = Query(..., description="Aranacak metin"), top_k: int = 5):
    try:
        results = search_similar_questions(q, top_k=top_k)
        return {"query": q, "results": results}
    except Exception as e:
        logger.error(f"Arama yapılırken hata: {e}")
        raise HTTPException(status_code=500, detail="Arama işlemi sırasında hata oluştu.")


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.error(f"HTTPException: {exc.detail} - Path: {request.url}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": True, "message": exc.detail},
    )


@app.get("/chroma-all")
def chroma_all():
    return list_all_chroma_questions()
