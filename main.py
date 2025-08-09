from fastapi import FastAPI, Depends, HTTPException, Request, Form, Query, status
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import json
import math
from pathlib import Path
from database import engine, SessionLocal
from models import Base, Question
from schemas import QuestionCreate
from ollama import Client
import logging

#Uygulamayı oluştur.
app = FastAPI()

#Veritabanı tablolarını oluştur.
Base.metadata.create_all(bind=engine)

#Ollama istemcisini başlat.
#Docker ortamında çalışırken host'u 'host.docker.internal' olarak ayarlayın.
client = Client(host='http://host.docker.internal:11434')

#HTML şablonlarının bulunduğu klasör.
#Jinja2 şablonlarını kullanmak için gerekli.
templates = Jinja2Templates(directory="templates")

#Her yerden erişime izin veren CORS ayarları.
#Bu, API'nin farklı kaynaklardan erişilmesine izin verir.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

#Soruların tutulacağı JSON dosyasının yolu.
QUESTIONS_FILE = Path("data/questions.json")

#Eğer dosya yoksa oluştur.
QUESTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
if not QUESTIONS_FILE.exists():
    QUESTIONS_FILE.touch()

#Veritabanı bağlantısı açıp, işlem bitince kapatan bir fonksiyon.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

#API'de hata oluşursa, kullanıcıya JSON formatında hata mesajı döner.
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": True, "message": exc.detail},
    )

#Ana sayfa. Eğer başarıyla eklenmişse mesaj gösterir, formu render eder.
@app.get("/", response_class=HTMLResponse)
def read_root(request: Request, success: int | None = Query(None)):
    context = {"request": request}
    if success == 1:
        context["success"] = "Soru başarıyla eklendi!"
    return templates.TemplateResponse("form.html", context)

#Yeni sorunun embedding'ini çıkarıyoruz.
@app.post("/add-question")
def add_question(question_data: QuestionCreate, db: Session = Depends(get_db)):
    new_embedding = get_embedding(question_data.question)

    #JSON dosyası boşsa veya bozuksa, boş liste başlatıyoruz.
    if QUESTIONS_FILE.stat().st_size == 0:
        data = []
    else:
        try:
            with open(QUESTIONS_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError:
            data = []

    #Var olan sorularla benzerlik kontrolü yapıyoruz. Yüksekse hata döneriz.
    for entry in data:
        existing_embedding = get_embedding(entry["question"])
        similarity = cosine_similarity(new_embedding, existing_embedding)

        if similarity > 0.85:
            raise HTTPException(
                status_code=409,
                detail=f"Benzer bir soru zaten var: '{entry['question']}' (Benzerlik: {similarity:.2f})"
            )

    #Yeni soruyu veritabanına ekliyoruz. Hata olursa logluyoruz.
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
        logging.error(f"Veritabanı hatası: {e}")
        print(f"Veritabanı hatası: {e}")
        raise

    #Yeni soruyu JSON dosyasına ekliyoruz.
    new_entry = {
        "question": question_data.question,
        "answer": question_data.answer,
        "keywords": question_data.keywords,
        "category": question_data.category
    }
    data.append(new_entry)
    with open(QUESTIONS_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)

    return {"message": "Soru eklendi", "id": new_question.id}

#Soru ekleme formunu gösterir.
@app.get("/form", response_class=HTMLResponse)
def get_form(request: Request):
    return templates.TemplateResponse("form.html", {"request": request})

#JSON dosyasını okuyoruz.
@app.post("/form")
async def post_form(
    request: Request,
    question: str = Form(...),
    answer: str = Form(...),
    keywords: str = Form(""),
    category: str = Form("diğer"),
    confirm: str | None = Form(None),
    db: Session = Depends(get_db),
):
    if QUESTIONS_FILE.stat().st_size == 0:
        data = []
    else:
        with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

    #Benzerlik kontrolü. Yüksekse kullanıcıya uyarı ve iki seçenek sunarız.
    if confirm is None:
        new_embedding = get_embedding(question)

        max_similarity = 0
        similar_question = None

        for entry in data:
            existing_embedding = get_embedding(entry["question"])
            sim = cosine_similarity(new_embedding, existing_embedding)
            if sim > max_similarity:
                max_similarity = sim
                similar_question = entry["question"]

        if max_similarity > 0.85:
            return templates.TemplateResponse(
                "form.html",
                {
                    "request": request,
                    "show_confirmation": True,
                    "similar_question": similar_question,
                    "similarity": max_similarity,
                    "question": question,
                    "answer": answer,
                    "keywords": keywords,
                    "category": category,
                },
            )

    #Kullanıcı eklemek istemezse, hata mesajı gösteririz ve ekleme yapmayız.
    if confirm == "no":
        return templates.TemplateResponse(
            "form.html",
            {
                "request": request,
                "error": "Soru eklenmedi.",
                "question": "",
                "answer": "",
                "keywords": "",
                "category": "diğer",
            },
        )

    #Yeni soruyu JSON dosyasına ekleriz.
    new_entry = {
        "question": question,
        "answer": answer,
        "keywords": keywords,
        "category": category,
    }
    data.append(new_entry)
    with open(QUESTIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    #Yeni soruyu veritabanına ekleriz. Hata olursa loglarız.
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
        logging.error(f"Veritabanı hatası: {e}")
        print(f"Veritabanı hatası: {e}")
        raise

    #Başarılı ekleme sonrası ana sayfaya geri yönlendiririz.
    return RedirectResponse(url="/?success=1", status_code=status.HTTP_303_SEE_OTHER)

#Verilen metnin embedding'ini çıkarır. Hata olursa mesaj döner.
def get_embedding(text: str):
    try:
        response = client.embeddings(model="bge-m3", prompt=text)
        return response.embedding
    except Exception as e:
        raise RuntimeError(f"Embedding çıkarılamadı: {e}")

#İki vektör arasındaki benzerliği hesaplar.
def cosine_similarity(vec1, vec2):
    dot = sum(a * b for a, b in zip(vec1, vec2))
    norm1 = math.sqrt(sum(a * a for a in vec1))
    norm2 = math.sqrt(sum(b * b for b in vec2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)
