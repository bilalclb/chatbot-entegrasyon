from fastapi import APIRouter, Depends, HTTPException, Request, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from models import Question
from schemas import QuestionCreate
from utils.embeddings import search_similar_questions, add_single_question_to_chroma
from utils.file_operations import read_json, write_json
from database import SessionLocal
from fastapi.templating import Jinja2Templates
from pathlib import Path
from routes.home import CATEGORIES
import logging

logger = logging.getLogger(__name__)

templates = Jinja2Templates(directory="templates")
router = APIRouter()

QUESTIONS_FILE = Path("data/questions.json")
QUESTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)

DUPLICATE_DISTANCE_THRESHOLD = 0.12

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/add-question")
def add_question(question_data: QuestionCreate, db: Session = Depends(get_db)):
    candidates = search_similar_questions(question_data.question, top_k=1)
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
    try:
        db.add(new_question)
        db.commit()
        db.refresh(new_question)
    except Exception as e:
        logger.error(f"Veritabanı hatası: {e}")
        raise

    add_single_question_to_chroma(new_question)

    data = read_json(QUESTIONS_FILE) if QUESTIONS_FILE.exists() else []
    data.append({
        "id": new_question.id,
        "question": question_data.question,
        "answer": question_data.answer,
        "keywords": question_data.keywords,
        "category": question_data.category,
    })
    write_json(QUESTIONS_FILE, data)
    logger.info(f"📄 JSON dosyasına eklendi: {QUESTIONS_FILE}")

    logger.info(f"[API] Yeni soru eklendi: '{question_data.question}' - Kategori: '{question_data.category}'")
    return {"message": "Soru eklendi", "id": new_question.id}


@router.get("/form", response_class=HTMLResponse)
def get_form(request: Request):
    return templates.TemplateResponse("form.html", {
        "request": request,
        "categories": CATEGORIES,
        "category": None,
        "question": "",
        "answer": "",
        "keywords": "",
        "error": None,
        "success": None,
        "show_confirmation": False,
    })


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
    
    if confirm is None:
        candidates = search_similar_questions(question, top_k=1)
        if candidates:
            top = candidates[0]
            logger.info(f"[Form] En yakın: '{top['question']}' (distance: {top['distance']:.4f})")
        
            return templates.TemplateResponse(
                "form.html",
                {
                    "request": request,
                    "categories": CATEGORIES,
                    "show_confirmation": True,
                    "similar_question": top["question"],
                    "distance": top["distance"],
                    "question": question,
                    "answer": answer,
                    "keywords": keywords,
                    "category": category,
                },
            )

    if confirm == "no":
        return templates.TemplateResponse(
            "form.html",
            {
                "request": request,
                "categories": CATEGORIES,
                "error": "Soru eklenmedi.",
                "question": "",
                "answer": "",
                "keywords": "",
                "category": None,
                "show_confirmation": False,
                "success": None,
            },
        )

    new_question = Question(
        question=question,
        answer=answer,
        keywords=keywords,
        category=category
    )
    try:
        db.add(new_question)
        db.commit()
        db.refresh(new_question)
    except Exception as e:
        logger.error(f"Veritabanı hatası: {e}")
        raise

    add_single_question_to_chroma(new_question)

    data = read_json(QUESTIONS_FILE) if QUESTIONS_FILE.exists() else []
    data.append({
        "id": new_question.id,
        "question": question,
        "answer": answer,
        "keywords": keywords,
        "category": category,
    })
    write_json(QUESTIONS_FILE, data)
    logger.info(f"📄 JSON dosyasına eklendi: {QUESTIONS_FILE}")

    logger.info(f"[Form] Yeni soru eklendi: '{question}' - Kategori: '{category}' - IP: {request.client.host}")
    return RedirectResponse(url="/?success=1", status_code=status.HTTP_303_SEE_OTHER)