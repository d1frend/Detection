from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from . import models, schemas, database

# Автоматическое создание таблиц в БД при запуске (если их нет)
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Abandoned Objects Detection System")


# Зависимость для получения сессии БД
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Эндпоинты ---

# 1. Прием события от ML (POST запрос)
@app.post("/api/events", response_model=schemas.EventResponse)
def create_event(event: schemas.EventCreate, db: Session = Depends(get_db)):
    # Превращаем Pydantic-схему в модель базы данных
    db_event = models.Event(**event.model_dump())
    db.add(db_event)
    db.commit()
    db.refresh(db_event)  # Получаем ID и дату, присвоенные базой
    return db_event


# 2. Получение списка событий для Frontend (GET запрос)
@app.get("/api/events", response_model=List[schemas.EventResponse])
def read_events(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    # Берем последние события, сортируем по времени (новые сверху)
    events = db.query(models.Event).order_by(models.Event.timestamp.desc()).offset(skip).limit(limit).all()
    return events


# 3. Обновление статуса события (подтвердить/отклонить)
@app.put("/api/events/{event_id}/status")
def update_status(event_id: int, status: str, db: Session = Depends(get_db)):
    event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    event.status = status
    db.commit()
    return {"message": "Status updated", "new_status": status}