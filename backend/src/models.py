from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON
from sqlalchemy.sql import func
from .database import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)

    # ID, который присвоил ML трекер (например, 42)
    tracking_object_id = Column(Integer, nullable=False)

    # Класс объекта (backpack, suitcase)
    class_name = Column(String, nullable=False)

    # Уверенность детекции (0.95)
    confidence = Column(Float, nullable=False)

    # Координаты рамки [x1, y1, x2, y2]
    # Используем JSON для хранения списка чисел
    bbox = Column(JSON, nullable=False)

    # Картинка события (кодированная в Base64 строка)
    # Используем Text, так как строка очень длинная
    image_base64 = Column(Text, nullable=True)

    # Время создания события (автоматически ставится текущее)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    # Статус события для оператора
    # Варианты: "new", "confirmed", "false_alarm"
    status = Column(String, default="new")