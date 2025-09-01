from pathlib import Path
from utils.file_operations import read_json, write_json
from config import settings

QUESTIONS_FILE = settings.QUESTIONS_FILE
QUESTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)

def save_question_to_json(question):
    data = read_json(QUESTIONS_FILE) if QUESTIONS_FILE.exists() else []
    data.append({
        "id": question.id,
        "question": question.question,
        "answer": question.answer,
        "keywords": question.keywords,
        "category": question.category,
    })
    write_json(QUESTIONS_FILE, data)

# Bu kod, soruları JSON dosyasına kaydetmek ve okumak için yardımcı işlevler sağlar.
# Dosya yoksa oluşturur ve mevcut verileri korur.