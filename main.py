import logging_config
import logging
from fastapi import FastAPI, HTTPException, Request, Query, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from database import engine, SessionLocal
from models import Base, Question
from routes.home import router as home_router
from routes.questions import router as questions_router
from sqlalchemy.orm import Session
from services.chroma_service import search_documents, list_documents
from services.chroma_sync_service import sync_db_questions_to_chroma
from config import ALLOWED_HEADERS, ALLOWED_METHODS, ALLOWED_ORIGINS

logger = logging.getLogger(__name__)

app = FastAPI()

@app.middleware("http")
async def add_client_ip_to_logs(request: Request, call_next):
    client_ip = logging_config.get_client_ip_from_request(request)
    logging_config.set_client_ip(client_ip)
    
    if request.url.path == "/debug-ip":
        logging_config.debug_ip_info(request)
    
    response = await call_next(request)
    return response

@app.get("/debug-ip")
async def debug_ip(request: Request):
    return {
        "client_host": request.client.host if request.client else None,
        "all_headers": dict(request.headers),
        "x_forwarded_for": request.headers.get("X-Forwarded-For"),
        "x_real_ip": request.headers.get("X-Real-IP"),
        "user_agent": request.headers.get("User-Agent")
    }

app.include_router(home_router)
Base.metadata.create_all(bind=engine)
app.include_router(questions_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=ALLOWED_METHODS,
    allow_headers=ALLOWED_HEADERS,
)

@app.on_event("startup")
def load_questions_on_startup():
    logger.info("📥 Veritabanındaki sorular ChromaDB ile senkronize ediliyor...")
    db: Session = SessionLocal()
    try:
        added, deleted = sync_db_questions_to_chroma(db)
        logger.info(f"✅ Chroma senkronu tamamlandı. Eklendi: {added}, Silindi: {deleted}")
    except Exception as e:
        logger.error(f"❌ Chroma senkron hatası: {e}")
    finally:
        db.close()


@app.get("/search")
def search(q: str = Query(..., description="Aranacak metin"), top_k: int = 5):
    try:
        results = search_documents(q, top_k=top_k)  # eski adı search_similar_questions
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
    return {"count": len(list_documents()), "items": list_documents()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
