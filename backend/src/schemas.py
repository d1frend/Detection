from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

# Базовая схема (общие поля)
class EventBase(BaseModel):
    tracking_object_id: int       # ID объекта от трекера
    class_name: str               # "backpack", "suitcase" и т.д.
    confidence: float             # Точность (0.95)
    bbox: List[float]             # Координаты [x1, y1, x2, y2]
    image_base64: Optional[str] = None # Картинка (может отсутствовать)

# Схема для СОЗДАНИЯ события (то, что присылает ML)
class EventCreate(EventBase):
    pass

# Схема для ОТВЕТА (то, что видит Frontend + ID из базы и время)
class EventResponse(EventBase):
    id: int
    timestamp: datetime
    status: str

    class Config:
        from_attributes = True  # Нужно для работы с базой данных (ORM)