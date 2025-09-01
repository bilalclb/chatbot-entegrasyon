from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

class QuestionCreate(BaseModel):
    question: str
    answer: str
    keywords: str
    category: str

#Bu kod, API’ye gelen ve giden verilerin biçimini tanımlar.