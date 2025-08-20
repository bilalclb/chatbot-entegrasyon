from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

class QuestionCreate(BaseModel):
    question: str
    answer: str
    keywords: str
    category: str
