from fastapi import APIRouter, Depends, Request, Form, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from database import SessionLocal
from schemas import QuestionCreate
from services.question_service import add_question_to_db
from services.chroma_service import search_documents
from fastapi.templating import Jinja2Templates
from config import TEMPLATES, TEMPLATES_DIR, settings  # settings import edildi
from routes.home import CATEGORIES
import logging

router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
logger = logging.getLogger(__name__)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/add-question")
def add_question_api(question_data: QuestionCreate, db: Session = Depends(get_db)):
    new_question = add_question_to_db(db, question_data)
    return {"message": "Soru eklendi", "id": new_question.id}


@router.get("/form")
def get_form(request: Request):
    context = {
        "request": request,
        "categories": CATEGORIES,
        "category": None,
        "question": "",
        "answer": "",
        "keywords": "",
        "error": None,
        "success": None,
        "show_confirmation": False,
    }
    return templates.TemplateResponse(TEMPLATES["form"], context)


@router.post("/form")
async def post_form(
    request: Request,
    question: str = Form(...),
    answer: str = Form(...),
    keywords: str = Form(""),
    category: str = Form("diger"),
    confirm: str | None = Form(None),
    db: Session = Depends(get_db),
):
    # Benzer soru kontrolü - sadece yüksek benzerlikte sor
    if confirm is None:
        candidates = search_documents(question, top_k=1)
        if candidates:
            top = candidates[0]
            distance = top.get("distance")
            
            # SADECE yüksek benzerlikte sor (distance <= threshold)
            if distance is not None and distance <= settings.DUPLICATE_DISTANCE_THRESHOLD:
                similarity_pct = (1 - distance) * 100
                logger.info(f"[FRONTEND] Yüksek benzerlik: {similarity_pct:.2f}%, kullanıcıya soruluyor")
                
                context = {
                    "request": request,
                    "categories": CATEGORIES,
                    "show_confirmation": True,
                    "similar_question": top["question"],
                    "distance": distance,
                    "question": question,
                    "answer": answer,
                    "keywords": keywords,
                    "category": category,
                }
                return templates.TemplateResponse(TEMPLATES["form"], context)
            else:
                # Düşük benzerlik, direkt ekle
                logger.info(f"[FRONTEND] Düşük benzerlik: {((1-distance)*100):.2f}%, direkt ekleniyor")

    # Kullanıcı benzer soruyu eklemek istemediğinde
    if confirm == "no":
        context = {
            "request": request,
            "categories": CATEGORIES,
            "error": "Soru eklenmedi.",
            "question": "",
            "answer": "",
            "keywords": "",
            "category": None,
            "show_confirmation": False,
            "success": None,
        }
        return templates.TemplateResponse(TEMPLATES["form"], context)

    # Yeni soruyu ekle
    question_data = QuestionCreate(
        question=question,
        answer=answer,
        keywords=keywords,
        category=category
    )
    
    try:
        add_question_to_db(db, question_data)
        return RedirectResponse(url="/?success=1", status_code=status.HTTP_303_SEE_OTHER)
    except Exception as e:
        # Backend'ten gelen hatalar için
        context = {
            "request": request,
            "categories": CATEGORIES,
            "error": str(e),
            "question": question,
            "answer": answer,
            "keywords": keywords,
            "category": category,
            "show_confirmation": False,
        }
        return templates.TemplateResponse(TEMPLATES["form"], context)
    
# Bu kod, FastAPI kullanarak soru ekleme formu sağlar.
# Form gönderildiğinde, benzer sorular kontrol edilir ve kullanıcıya onay sorulur
# Eğer kullanıcı onay verirse veya benzer soru yoksa, yeni soru veritabanına eklenir.
# Başarı durumunda anasayfaya yönlendirilir, hata durumunda form tekrar gösterilir.