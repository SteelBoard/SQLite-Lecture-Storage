import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from database.models import Base

class Database:

    def __init__(self, db_path="data/lectures.db"):
        self.db_path = db_path
        self.engine = None
        self.session = None

    def init_database(self):
        os.makedirs("data", exist_ok=True)
        self.engine = create_engine(f'sqlite:///{self.db_path}')
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)

    def get_session(self):
        return self.session()
