# 🏗 Архитектура системы детекции оставленных объектов

## 📐 Общая схема

```
┌──────────────────────────────────────────────────────────────────┐
│                      Detection System                             │
└──────────────────────────────────────────────────────────────────┘
                               │
                               ▼
        ┌──────────────────────────────────────────┐
        │         Video Source (RTSP/File)         │
        └──────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                          ML Service                              │
│  ┌────────────────┐    ┌────────────────┐    ┌───────────────┐ │
│  │  YOLOv11       │───▶│   ByteTrack    │───▶│ Event Logic   │ │
│  │  Detection     │    │   Tracking     │    │  (Abandoned)  │ │
│  └────────────────┘    └────────────────┘    └───────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                               │
                               │ HTTP POST
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend API (FastAPI)                       │
│  ┌────────────────┐    ┌────────────────┐    ┌───────────────┐ │
│  │   REST API     │───▶│  SQLAlchemy    │───▶│  PostgreSQL   │ │
│  │   Endpoints    │    │     ORM        │    │   Database    │ │
│  └────────────────┘    └────────────────┘    └───────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                               │
                               │ HTTP GET/PUT
                               ▼
                    ┌──────────────────────┐
                    │   Frontend / Client  │
                    │  (Browser, Mobile)   │
                    └──────────────────────┘
```

## 🎯 Компоненты системы

### 1. ML Service (Сервис машинного обучения)

**Технологии:**
- Python 3.10
- Ultralytics (YOLOv11 + ByteTrack)
- OpenCV
- NumPy

**Основные модули:**

```
ml_service/src/main.py
├── Video Input Handler
│   ├── cv2.VideoCapture()
│   └── Frame preprocessing
│
├── YOLO Detection
│   ├── Model loading (yolo11n.pt)
│   ├── Object detection
│   └── Class filtering (person, backpack, handbag, suitcase)
│
├── ByteTrack Tracking
│   ├── ID assignment
│   ├── Cross-frame tracking
│   └── TrackedObject management
│
├── Ownership Logic
│   ├── IoU calculation
│   ├── Owner detection
│   └── Abandonment detection
│
└── Event Sender
    ├── Frame encoding (Base64)
    ├── JSON payload creation
    └── HTTP POST to Backend
```

**Классы данных:**

```python
class TrackedObject:
    tid: int                    # Tracking ID
    bbox: tuple                 # [x1, y1, x2, y2]
    class_id: int               # YOLO class ID
    appeared_frame: int         # Кадр появления
    last_seen_frame: int        # Последний кадр с объектом
    owner_id: int | None        # ID владельца (person)
    last_owner_frame: int       # Последний кадр с владельцем
    last_person_near_frame: int # Последний кадр с человеком рядом
    flagged_left: bool          # Флаг "оставлен"
```

**Алгоритм работы:**

```
┌─────────────────────────────────────────────────┐
│ 1. Read Frame                                    │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ 2. YOLO Detection                                │
│    - Detect objects (person, bag classes)       │
│    - Get bboxes, classes, confidences           │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ 3. ByteTrack                                     │
│    - Assign unique IDs                           │
│    - Link objects between frames                │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ 4. Update TrackedObjects dictionary             │
│    - Add new objects                             │
│    - Update existing objects                     │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ 5. For each object:                              │
│    a) Find nearest person (by IoU)              │
│    b) If IoU > threshold → assign owner         │
│    c) Track time since last seen with owner     │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ 6. Check abandonment condition                  │
│    If (time_alone > LEFT_SECONDS):              │
│       → SEND EVENT TO BACKEND                   │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ 7. Cleanup old tracks                           │
└─────────────────────────────────────────────────┘
                    ↓
               Loop to step 1
```

### 2. Backend API (REST API сервис)

**Технологии:**
- FastAPI 0.104.1
- SQLAlchemy 2.0.23
- PostgreSQL 15
- Pydantic 2.5.2

**Архитектура backend:**

```
backend/src/
├── main.py              # FastAPI app, endpoints
├── models.py            # SQLAlchemy models
├── schemas.py           # Pydantic schemas
├── database.py          # DB connection
├── config.py            # Settings
└── routers/
    └── events.py        # Additional routes
```

**Модель данных (Event):**

```python
class Event(Base):
    __tablename__ = "events"
    
    id: int                      # Primary Key
    tracking_object_id: int      # ID от трекера
    class_name: str              # "backpack", "handbag"...
    confidence: float            # 0.0 - 1.0
    bbox: JSON                   # [x1, y1, x2, y2]
    image_base64: Text           # Кадр в Base64
    timestamp: DateTime          # Время события
    status: str                  # "new", "confirmed", "false_alarm"
```

**API Endpoints:**

```
┌──────────────────────────────────────────────────────┐
│                   API Endpoints                       │
├──────────────────────────────────────────────────────┤
│                                                       │
│  POST   /api/events                                   │
│         ├─ Создать новое событие                     │
│         └─ Body: EventCreate (JSON)                  │
│                                                       │
│  GET    /api/events                                   │
│         ├─ Получить список событий                   │
│         └─ Query: skip, limit                        │
│                                                       │
│  PUT    /api/events/{id}/status                       │
│         ├─ Обновить статус                           │
│         └─ Query: status                             │
│                                                       │
│  GET    /docs                                         │
│         └─ Swagger UI документация                   │
│                                                       │
└──────────────────────────────────────────────────────┘
```

**Pydantic Schemas:**

```python
EventBase:
    tracking_object_id: int
    class_name: str
    confidence: float
    bbox: List[float]
    image_base64: Optional[str]

EventCreate(EventBase):
    # Для создания события (от ML)
    pass

EventResponse(EventBase):
    # Для ответа клиенту
    id: int
    timestamp: datetime
    status: str
```

### 3. PostgreSQL Database

**Схема базы данных:**

```sql
CREATE TABLE events (
    id SERIAL PRIMARY KEY,
    tracking_object_id INTEGER NOT NULL,
    class_name VARCHAR NOT NULL,
    confidence FLOAT NOT NULL,
    bbox JSON NOT NULL,
    image_base64 TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    status VARCHAR DEFAULT 'new'
);

CREATE INDEX idx_events_timestamp ON events(timestamp DESC);
CREATE INDEX idx_events_status ON events(status);
```

**Persistence:**

```
┌─────────────────────────────────────┐
│        Docker Volume                 │
│     postgres_data                    │
│                                      │
│  ┌──────────────────────────────┐  │
│  │  /var/lib/postgresql/data    │  │
│  │  ├── base/                   │  │
│  │  ├── global/                 │  │
│  │  ├── pg_wal/                 │  │
│  │  └── ...                     │  │
│  └──────────────────────────────┘  │
└─────────────────────────────────────┘
```

## 🔄 Поток данных (Data Flow)

### 1. Детекция оставленного объекта

```
Video Frame
    │
    ▼
[YOLOv11 Detection]
    │
    ├─▶ person: bbox1, ID=15
    └─▶ backpack: bbox2, ID=42
         │
         ▼
[ByteTrack Tracking]
    │
    └─▶ Assign/Update IDs
         │
         ▼
[Ownership Logic]
    │
    ├─▶ Calculate IoU(person, backpack)
    ├─▶ IoU = 0.15 → backpack.owner_id = 15
    └─▶ Track time since last seen together
         │
         ▼
[Abandonment Check]
    │
    └─▶ If time_alone > 4s → ABANDONED!
         │
         ▼
[Event Creation]
    │
    ├─▶ Encode frame to Base64
    ├─▶ Create JSON payload
    └─▶ HTTP POST to Backend
         │
         ▼
[Backend API]
    │
    ├─▶ Validate with Pydantic
    ├─▶ Save to PostgreSQL
    └─▶ Return 200 OK
```

### 2. Получение событий через API

```
Client (Browser)
    │
    │ GET /api/events
    ▼
[Backend API]
    │
    ├─▶ Parse query params (skip, limit)
    ├─▶ Query database via SQLAlchemy
    │   SELECT * FROM events
    │   ORDER BY timestamp DESC
    │   LIMIT 100
    │
    └─▶ Serialize to JSON (Pydantic)
         │
         ▼
Client receives:
[
  {
    "id": 1,
    "tracking_object_id": 42,
    "class_name": "backpack",
    "bbox": [100, 200, 300, 400],
    "image_base64": "...",
    "timestamp": "2025-11-26T12:34:56Z",
    "status": "new"
  }
]
```

## 🐳 Docker Architecture

### Сервисы и взаимосвязи

```
┌─────────────────────────────────────────────────────────┐
│                    Docker Network                        │
│                   (detection_default)                    │
│                                                          │
│  ┌────────────────┐  ┌────────────────┐  ┌──────────┐ │
│  │  abandoned_ml  │  │abandoned_backend│  │abandoned │ │
│  │                │  │                 │  │   _db    │ │
│  │  ML Service    │  │   Backend API   │  │PostgreSQL│ │
│  │                │  │                 │  │          │ │
│  │  Port: -       │  │  Port: 8000     │  │Port: 5432│ │
│  └────────────────┘  └────────────────┘  └──────────┘ │
│         │                     │                  │      │
│         │  HTTP: backend:8000 │                  │      │
│         └────────────────────▶│                  │      │
│                               │                  │      │
│                               │ SQL: db:5432     │      │
│                               └─────────────────▶│      │
│                                                          │
└─────────────────────────────────────────────────────────┘
              │                     │                │
              │                     │                │
         (internal)            Host: 8000       Host: 5432
                                   │                │
                                   ▼                ▼
                            localhost:8000   localhost:5432
```

### Docker Volumes

```
┌────────────────────────────────────────┐
│         Host Machine                    │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │  ./backend  ──▶  /app (backend)   │ │  Hot-reload
│  └───────────────────────────────────┘ │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │  ./ml_service ──▶ /app (ml)      │ │  Hot-reload
│  └───────────────────────────────────┘ │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │  postgres_data (named volume)     │ │  Persistent
│  │    ──▶ /var/lib/postgresql/data  │ │
│  └───────────────────────────────────┘ │
└────────────────────────────────────────┘
```

## 📊 Конфигурация параметров

### ML Service Environment Variables

```bash
BACKEND_URL=http://backend:8000    # URL бэкенда
RTSP_URL=video.mp4                  # Видео источник
```

### Backend Environment Variables

```bash
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password123
POSTGRES_DB=abandoned_db
POSTGRES_HOST=db                    # Имя сервиса в Docker
POSTGRES_PORT=5432
```

### Параметры детекции (ml_service/src/main.py)

```python
# YOLO классы
PERSON_CLASS = 0
LEFT_OBJECT_CLASSES = {24, 26, 28}  # backpack, handbag, suitcase

# Параметры трекинга
MAX_COORD_DIST = 40          # Макс. расстояние между центрами bbox
APPEAR_WINDOW = 12           # Окно появления (frames)
MIN_INITIAL_IOU = 0.05      # Минимальный IoU для привязки владельца

# Логика оставления
LEFT_SECONDS = 4            # Порог времени (секунды)

# Фильтрация детекций
OBJ_CONF_THR = 0.4          # Confidence threshold
MIN_OBJ_AREA_FRAC = 0.0005  # Мин. размер объекта (от площади кадра)
MAX_OBJ_AREA_FRAC = 0.2     # Макс. размер объекта
```

## 🔐 Безопасность

### Сетевая изоляция

```
┌──────────────────────────────────────────────┐
│          Docker Internal Network              │
│                                               │
│  ml_service ──▶ backend (HTTP)               │
│  backend ──▶ db (PostgreSQL)                 │
│                                               │
│  Внешний доступ ТОЛЬКО к:                    │
│    - backend:8000 → localhost:8000           │
│    - db:5432 → localhost:5432 (для админа)   │
│                                               │
│  ml_service: НЕТ внешних портов ✅           │
└──────────────────────────────────────────────┘
```

### Рекомендации для production

1. **Не экспонировать порт БД** наружу
2. **Использовать secrets** для паролей
3. **Добавить Nginx** как reverse proxy
4. **Настроить SSL/TLS**
5. **Ограничить rate limit** на API

## 📈 Масштабирование

### Horizontal Scaling (несколько камер)

```
┌─────────┐  ┌─────────┐  ┌─────────┐
│  ML #1  │  │  ML #2  │  │  ML #3  │
│ Camera1 │  │ Camera2 │  │ Camera3 │
└─────────┘  └─────────┘  └─────────┘
     │            │            │
     └────────────┴────────────┘
                  │
                  ▼
           ┌─────────────┐
           │   Backend   │
           │  (Load Bal) │
           └─────────────┘
                  │
                  ▼
           ┌─────────────┐
           │ PostgreSQL  │
           │  (Primary)  │
           └─────────────┘
```

### Vertical Scaling (GPU)

```dockerfile
# ml_service/Dockerfile
FROM nvidia/cuda:11.8-runtime-ubuntu22.04

# ... install PyTorch with CUDA ...

# docker-compose.yml
services:
  ml_service:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

## 🎯 Ключевые алгоритмы

### 1. IoU (Intersection over Union)

```python
def iou(boxA, boxB):
    # Intersection
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    inter = max(0, xB - xA) * max(0, yB - yA)
    
    # Union
    areaA = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    areaB = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
    union = areaA + areaB - inter
    
    return inter / union if union > 0 else 0
```

### 2. Логика владения

```python
# Для нового объекта
if object.owner_id is None:
    for person in persons:
        iou_score = iou(person.bbox, object.bbox)
        if iou_score > MIN_INITIAL_IOU:
            object.owner_id = person.id
            object.last_owner_frame = current_frame
            break

# Для существующего объекта с владельцем
else:
    # Проверяем, есть ли кто-то рядом
    for person in persons:
        if iou(person.bbox, object.bbox) > 0.05:
            object.last_owner_frame = current_frame
            break
```

### 3. Определение оставления

```python
time_alone = (current_frame - object.last_owner_frame) / fps

if time_alone > LEFT_SECONDS:
    if not object.flagged_left:
        object.flagged_left = True
        send_event_to_backend(object, frame)
```

## 📚 Технические детали

### Форматы данных

**Event JSON (ML → Backend):**
```json
{
  "tracking_object_id": 42,
  "class_name": "backpack",
  "confidence": 0.91,
  "bbox": [100.5, 200.3, 300.7, 400.2],
  "image_base64": "/9j/4AAQSkZJRg..."
}
```

**Event Response (Backend → Client):**
```json
{
  "id": 1,
  "tracking_object_id": 42,
  "class_name": "backpack",
  "confidence": 0.91,
  "bbox": [100.5, 200.3, 300.7, 400.2],
  "image_base64": "...",
  "timestamp": "2025-11-26T12:34:56.789Z",
  "status": "new"
}
```

## 🔍 Мониторинг и логирование

### Логи ML Service

```
🚀 ML сервис запущен и обрабатывает видео...
Загрузка модели yolo11n.pt...
✅ Модель yolo11n.pt успешно загружена
📡 Отправка события: backpack ID=42
✅ Событие успешно сохранено в БД
```

### Логи Backend

```
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     POST /api/events - 200 OK
INFO:     GET /api/events - 200 OK
```

---

**Документ описывает полную архитектуру системы детекции оставленных объектов** 🏗️

