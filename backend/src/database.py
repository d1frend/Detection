from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

# Создаем движок подключения (Engine)
engine = create_engine(settings.DATABASE_URL)

# Создаем фабрику сессий (через нее мы будем делать запросы)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для наших моделей (таблиц)
Base = declarative_base()

# Функция, которая будет выдавать сессию для каждого запроса API
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()