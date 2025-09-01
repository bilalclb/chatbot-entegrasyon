from sqlalchemy import Column, Integer, String
from database import Base

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(String, nullable=False)
    answer = Column(String, nullable=False)
    keywords = Column(String)
    category = Column(String)

#Bu kod, veritabanında kullanılacak tabloyu tanımlar.