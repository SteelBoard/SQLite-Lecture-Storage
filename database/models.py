from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

Base = declarative_base()

class Lecture(Base):
    __tablename__ = 'lectures'

    id = Column(Integer, autoincrement=True, primary_key=True)
    title = Column(String(100), nullable=False)
    subject = Column(String(100))
    short_description = Column(String(200))
    content = Column(Text)
    word_count = Column(Integer, nullable=False)
    is_favourite = Column(Boolean, default=False)




