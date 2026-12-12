"""Підключення до бази даних SQLite."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .models import Base

DEFAULT_URL = "sqlite:///upwatch.db"


def make_session_factory(url: str = DEFAULT_URL):
    """Створює таблиці (якщо їх ще немає) і повертає фабрику сесій."""
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)
