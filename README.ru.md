# 🎯 Система детекции оставленных объектов

Автоматическая система обнаружения и отслеживания оставленных предметов в видеопотоке с использованием YOLOv11 и ByteTrack.

## 📋 Содержание

- [Описание](#описание)
- [Быстрый старт](#быстрый-старт)
- [Архитектура](#архитектура)
- [API](#api)
- [Настройка](#настройка)
- [Устранение неполадок](#устранение-неполадок)

## 🎬 Описание

Данная система реализует полный pipeline для обнаружения оставленных объектов:

1. **Детекция объектов** - YOLOv11 находит на каждом кадре людей и объекты (сумки, рюкзаки, чемоданы)
2. **Трекинг** - ByteTrack присваивает уникальные ID и отслеживает объекты между кадрами
3. **Логика определения** - Анализирует взаимосвязь "человек-объект" и определяет момент оставления
4. **События** - Формирует и сохраняет события в базу данных с кадром-снимком

### Основные возможности

✅ Детекция людей и объектов классов: backpack, handbag, suitcase  
✅ Трекинг объектов с присвоением уникальных ID  
✅ Определение "владельца" объекта  
✅ Автоматическое обнаружение оставленных объектов  
✅ REST API для доступа к событиям  
✅ Сохранение снимков с событиями  
✅ Настраиваемые параметры детекции  

## 🚀 Быстрый старт

### Требования

- Docker 20.10+
- Docker Compose 2.0+
- Минимум 4GB свободной RAM
- (Опционально) NVIDIA GPU для ускорения

### Установка за 3 шага

```bash
# 1. Клонируйте и перейдите в директорию
cd Detection

# 2. Создайте .env файл из шаблона
cp .env.example .env

# 3. Запустите систему
docker-compose up --build
```

### Проверка работы

После запуска откройте в браузере:

- **API документация**: http://localhost:8000/docs
- **Список событий**: http://localhost:8000/api/events

## 🏗 Архитектура

```
┌─────────────────┐      ┌──────────────┐      ┌─────────────┐
│   ML Service    │─────▶│   Backend    │─────▶│ PostgreSQL  │
│  (YOLOv11 +     │      │  (FastAPI)   │      │             │
│   ByteTrack)    │      │              │      │             │
└─────────────────┘      └──────────────┘      └─────────────┘
        │                        │
        │                        │
        ▼                        ▼
   Video Input              HTTP Events
 (RTSP/File)            (JSON + Base64)
```

### Компоненты

#### 1. ML Service
- **Технологии**: Python, Ultralytics, OpenCV
- **Задачи**: 
  - Детекция объектов на каждом кадре
  - Трекинг объектов между кадрами
  - Определение оставленных объектов
  - Отправка событий в Backend

#### 2. Backend API
- **Технологии**: FastAPI, SQLAlchemy, PostgreSQL
- **Задачи**:
  - Прием и хранение событий от ML
  - REST API для Frontend/клиентов
  - Управление статусами событий

#### 3. База данных
- **Технология**: PostgreSQL 15
- **Хранит**: События, метаданные, изображения (Base64)

## 📊 Pipeline детекции

### Шаг 1: Детекция (YOLOv11)

На каждом кадре модель YOLO обнаруживает объекты:

```python
# Входные данные
frame: np.ndarray  # Кадр видео

# Выходные данные
detections = [
    {
        "bbox": [x1, y1, x2, y2],
        "class": "person",
        "confidence": 0.97
    },
    {
        "bbox": [x1, y1, x2, y2],
        "class": "backpack",
        "confidence": 0.91
    }
]
```

### Шаг 2: Трекинг (ByteTrack)

Присваивает уникальный ID каждому объекту:

```python
tracked_objects = {
    42: {  # Уникальный tracking ID
        "bbox": [x1, y1, x2, y2],
        "class": "backpack",
        "owner_id": 15,  # ID человека-владельца
        "last_seen_with_owner": 1234.5  # Время
    }
}
```

### Шаг 3: Определение оставленного объекта

**Алгоритм:**

1. Для каждого объекта ищем ближайшего человека (по IoU)
2. Если IoU > threshold → это "владелец"
3. Засекаем время с момента, когда владелец последний раз был рядом
4. Если `time_alone > LEFT_SECONDS` → СОБЫТИЕ!

```python
# Параметры (настраиваемые)
LEFT_SECONDS = 4          # Порог времени
MIN_INITIAL_IOU = 0.05    # Минимальное перекрытие для владения
```

### Шаг 4: Формирование события

```json
{
  "timestamp": "2025-11-26T12:34:56Z",
  "tracking_object_id": 42,
  "class_name": "backpack",
  "confidence": 1.0,
  "bbox": [100.5, 200.3, 300.7, 400.2],
  "image_base64": "/9j/4AAQSkZJRg...",
  "status": "new"
}
```

## 🔧 Настройка параметров

### Параметры детекции (ml_service/src/main.py)

```python
# Классы для трекинга
PERSON_CLASS = 0
LEFT_OBJECT_CLASSES = {24, 26, 28}  # backpack, handbag, suitcase

# Параметры трекинга
MAX_COORD_DIST = 40          # Макс. расстояние между центрами bbox
APPEAR_WINDOW = 12           # Окно появления (кадры)
MIN_INITIAL_IOU = 0.05      # Мин. IoU для определения владельца
LEFT_SECONDS = 4            # Время до "оставлен" (секунды)

# Фильтрация детекций
OBJ_CONF_THR = 0.4          # Порог уверенности
MIN_OBJ_AREA_FRAC = 0.0005  # Мин. размер объекта (от площади кадра)
MAX_OBJ_AREA_FRAC = 0.2     # Макс. размер объекта
```

### Переменные окружения (.env)

```bash
# База данных
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=abandoned_db

# ML сервис
RTSP_URL=video.mp4                    # Путь к видео или RTSP
BACKEND_URL=http://backend:8000       # URL бэкенда
```

## 📡 API Reference

### GET /api/events

Получить список всех событий.

**Параметры:**
- `skip` (int, optional): Пропустить N записей (default: 0)
- `limit` (int, optional): Максимум записей (default: 100)

**Пример запроса:**
```bash
curl http://localhost:8000/api/events?skip=0&limit=10
```

**Ответ:**
```json
[
  {
    "id": 1,
    "tracking_object_id": 42,
    "class_name": "backpack",
    "confidence": 0.91,
    "bbox": [100, 200, 300, 400],
    "image_base64": "...",
    "timestamp": "2025-11-26T12:34:56Z",
    "status": "new"
  }
]
```

### POST /api/events

Создать новое событие (используется ML сервисом).

**Body:**
```json
{
  "tracking_object_id": 42,
  "class_name": "backpack",
  "confidence": 0.91,
  "bbox": [100, 200, 300, 400],
  "image_base64": "base64_encoded_image"
}
```

### PUT /api/events/{event_id}/status

Обновить статус события.

**Параметры:**
- `event_id` (int): ID события
- `status` (str): Новый статус (`new`, `confirmed`, `false_alarm`)

**Пример:**
```bash
curl -X PUT "http://localhost:8000/api/events/1/status?status=confirmed"
```

## 🎥 Работа с видео

### Локальный видеофайл

1. Поместите видеофайл в `ml_service/`
2. Обновите `.env`: `RTSP_URL=video.mp4`
3. Перезапустите: `docker-compose restart ml_service`

### RTSP поток

1. Обновите `.env`: `RTSP_URL=rtsp://username:password@ip:port/stream`
2. Перезапустите ML сервис

### Использование папки videos

Раскомментируйте в `docker-compose.yml`:

```yaml
volumes:
  - ./ml_service:/app
  - ./videos:/app/videos  # <-- Эта строка
```

Затем: `RTSP_URL=videos/test.mp4`

## 🐛 Устранение неполадок

### Проверка системы

```bash
python scripts/check_system.py
```

### Проблема: Модель не скачивается

**Симптомы:**
```
❌ Ошибка загрузки модели: ...
```

**Решение:**
- Проверьте интернет-соединение
- Модель скачивается автоматически при первом запуске (~6MB)
- Если проблема сохраняется, модель откатится на yolov8n.pt

### Проблема: База данных недоступна

**Симптомы:**
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Решение:**
```bash
# 1. Проверьте статус
docker-compose ps

# 2. Проверьте логи БД
docker-compose logs db

# 3. Убедитесь, что порт 5432 свободен
netstat -an | grep 5432  # Linux/Mac
Get-NetTCPConnection -LocalPort 5432  # Windows

# 4. Перезапустите
docker-compose restart db
```

### Проблема: Видео не открывается

**Симптомы:**
```
Ошибка: Не удалось открыть видео.
```

**Решение:**
- Проверьте путь к файлу в `.env`
- Убедитесь, что файл существует
- Для RTSP проверьте доступность потока:
  ```bash
  ffplay rtsp://your-stream-url
  ```

### Просмотр логов

```bash
# Все сервисы
docker-compose logs -f

# Конкретный сервис
docker-compose logs -f ml_service
docker-compose logs -f backend
docker-compose logs -f db

# Последние 100 строк
docker-compose logs --tail=100 ml_service
```

### Перезапуск отдельного сервиса

```bash
docker-compose restart ml_service
docker-compose restart backend
```

### Полная пересборка

```bash
# Остановка и удаление
docker-compose down -v

# Пересборка и запуск
docker-compose up --build
```

## 📈 Метрики и оценка качества

### Метрики детекции

- **mAP@0.5** - Mean Average Precision при IoU=0.5
- **F1 Score** - Гармоническое среднее precision и recall
- **Precision** - Доля правильных детекций среди всех
- **Recall** - Доля найденных объектов среди всех реальных

### Метрики трекинга

- **MOTA** (Multiple Object Tracking Accuracy)
  - Учитывает ошибки: False Positives, Missed Targets, ID Switches
  - Формула: MOTA = 1 - (FP + FN + IDS) / GT

- **IDF1** - ID F1 Score
  - Оценивает качество присвоения ID

## 🛠 Разработка

### Структура проекта

```
Detection/
├── backend/
│   ├── src/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI app
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── schemas.py       # Pydantic schemas
│   │   ├── database.py      # DB config
│   │   ├── config.py        # Settings
│   │   └── routers/
│   │       ├── __init__.py
│   │       └── events.py
│   ├── Dockerfile
│   └── requirements.txt
├── ml_service/
│   ├── src/
│   │   ├── __init__.py
│   │   └── main.py          # Detection + Tracking
│   ├── Dockerfile
│   └── requirements.txt
├── scripts/
│   ├── check_system.py      # Проверка системы
│   └── download_test_video.py
├── docker-compose.yml
├── .env
├── .env.example
├── .gitignore
├── .dockerignore
├── Makefile
└── README.md
```

### Полезные команды (Make)

```bash
make help           # Показать все команды
make build          # Собрать образы
make up             # Запустить сервисы
make down           # Остановить сервисы
make logs           # Показать логи
make logs-ml        # Логи ML сервиса
make clean          # Полная очистка
make ps             # Статус контейнеров
```

### Локальная разработка (без Docker)

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Настройте PostgreSQL локально и обновите .env
uvicorn src.main:app --reload
```

#### ML Service

```bash
cd ml_service
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Укажите локальное видео в переменной RTSP_URL
python src/main.py
```

## 📚 Датасет и обучение

### Используемый датасет

**COCO (Common Objects in Context)**
- Размер: ~123K изображений
- Релевантные классы: person, backpack, handbag, suitcase

### Дообучение (Fine-tuning)

Для улучшения качества на специфичных сценах:

1. Соберите датасет с вашими камерами
2. Аннотируйте в формате YOLO (или COCO)
3. Используйте скрипт обучения:

```python
from ultralytics import YOLO

# Загрузка предобученной модели
model = YOLO('yolo11n.pt')

# Дообучение
model.train(
    data='your_dataset.yaml',
    epochs=50,
    imgsz=640,
    batch=16,
    name='abandoned_objects'
)
```

## 🔐 Безопасность

⚠️ **Важные рекомендации:**

1. **Измените пароли по умолчанию** в `.env`
2. **Не коммитьте** `.env` в Git
3. **Используйте HTTPS** для production API
4. **Ограничьте доступ** к портам через firewall
5. **Регулярно обновляйте** зависимости

### Пример production .env

```bash
# Сильный пароль
POSTGRES_PASSWORD=Str0ng!P@ssw0rd#2025

# SSL/TLS для PostgreSQL
POSTGRES_SSLMODE=require

# HTTPS для backend (через reverse proxy)
BACKEND_URL=https://api.yourdomain.com
```

## 🚀 Деплой в production

### Рекомендации

1. **Используйте Nginx** как reverse proxy
2. **Настройте SSL/TLS** сертификаты (Let's Encrypt)
3. **Логирование** в файлы или ELK stack
4. **Мониторинг** через Prometheus + Grafana
5. **Backup** базы данных (pg_dump)

### Docker Compose для production

```yaml
# docker-compose.prod.yml
services:
  backend:
    restart: always
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

Запуск:
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## 📝 Roadmap / TODO

- [ ] Веб-интерфейс для просмотра событий
- [ ] Дообучение модели на специфичных классах bag-like
- [ ] Поддержка нескольких камер одновременно
- [ ] Интеграция с Telegram/Email уведомлениями
- [ ] Экспорт событий в CSV/Excel
- [ ] GPU поддержка (NVIDIA CUDA)
- [ ] Кластеризация событий
- [ ] Аналитика и статистика
- [ ] Интеграция с системами контроля доступа

## 🤝 Контрибуция

Мы приветствуем вклад в проект!

### Как контрибутить

1. Fork репозитория
2. Создайте ветку: `git checkout -b feature/amazing-feature`
3. Commit изменений: `git commit -m 'Add amazing feature'`
4. Push в ветку: `git push origin feature/amazing-feature`
5. Откройте Pull Request

### Стиль кода

- Python: PEP 8
- Docstrings: Google style
- Type hints: обязательны для публичных функций

## 📄 Лицензия

MIT License - см. файл LICENSE

## 📧 Контакты

Если у вас есть вопросы или предложения:

- Создайте Issue в GitHub
- Pull Request приветствуются!

---

**Сделано с ❤️ для безопасности**

