from pydantic import BaseModel

class QuestionCreate(BaseModel):
    question: str
    answer: str
    keywords: str
    category: str
