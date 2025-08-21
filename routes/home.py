from fastapi import APIRouter, Request, Query
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import logging
from config import TEMPLATES_DIR, TEMPLATES

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

CATEGORIES = ["Tahakkuk", "Tahsilat", "Diğer"]

@router.get("/", response_class=HTMLResponse)
def read_root(request: Request, success: int | None = Query(None)):
    try: 
        context = {
            "request": request,
            "categories": CATEGORIES,
            "category": None,
            "question": "",
            "answer": "",
            "keywords": "",
            "error": None,
            "show_confirmation": False,
        }
        
        if success == 1:
            context["success"] = "Soru başarıyla eklendi!"
        return templates.TemplateResponse(TEMPLATES["form"], context)
    except Exception as e:
        logger.error(f"Anasayfa render hatası: {e}", exc_info=True)
        return templates.TemplateResponse(TEMPLATES["error"], {"request": request, "message": "Bir hata oluştu."})