# Changelog

Все важные изменения в проекте документируются в этом файле.

## [1.0.0] - 2025-11-26

### Добавлено
- ✨ Полная реализация системы детекции оставленных объектов
- 🤖 Интеграция YOLOv11 для детекции объектов
- 📊 Трекинг объектов с использованием ByteTrack (через Ultralytics)
- 🎯 Логика определения оставленных объектов
- 🚀 FastAPI backend для управления событиями
- 🗄️ PostgreSQL база данных для хранения событий
- 🐳 Docker и Docker Compose конфигурация
- 📝 Подробная документация (README.md, README.ru.md)
- 🔧 Скрипты для быстрого запуска (start.sh, start.bat)
- 📦 Makefile с полезными командами
- ✅ Healthcheck для базы данных
- 🎨 .dockerignore и .gitignore для оптимизации
- 📋 .env.example с шаблоном конфигурации
- 🔍 Скрипт проверки системы (scripts/check_system.py)
- 📥 Скрипт загрузки тестового видео (scripts/download_test_video.py)
- 📚 QUICKSTART.md для быстрого старта

### Технические детали

#### Backend (FastAPI)
- Endpoints для создания и получения событий
- Обновление статусов событий (new/confirmed/false_alarm)
- SQLAlchemy ORM для работы с БД
- Pydantic схемы для валидации
- Автоматическое создание таблиц при запуске
- Поддержка Base64 изображений

#### ML Service
- YOLOv11n модель (автоматическая загрузка)
- Детекция классов: person, backpack, handbag, suitcase
- Трекинг с присвоением уникальных ID
- Логика определения владельца объекта
- Настраиваемые параметры:
  - LEFT_SECONDS: время до "оставлен" (4 сек)
  - OBJ_CONF_THR: порог уверенности (0.4)
  - MIN_OBJ_AREA_FRAC, MAX_OBJ_AREA_FRAC: фильтрация по размеру
- Поддержка RTSP потоков и видеофайлов
- Зацикливание видео для демонстрации
- Отправка событий в Backend через REST API

#### Database
- PostgreSQL 15 Alpine
- Таблица events с полями:
  - id, tracking_object_id, class_name
  - confidence, bbox (JSON), image_base64
  - timestamp, status
- Persistent volumes для сохранения данных
- Healthcheck для проверки готовности

#### Docker
- Multi-stage не используется (простота)
- Оптимизированные Dockerfile для backend и ml_service
- Установка системных зависимостей для OpenCV
- Кэширование слоев для быстрой пересборки
- Автоматическая установка Python зависимостей
- Volumes для hot-reload в разработке

### Конфигурация

#### Параметры детекции (настраиваемые)
```python
MAX_COORD_DIST = 40
APPEAR_WINDOW = 12
MIN_INITIAL_IOU = 0.05
LEFT_SECONDS = 4
OBJ_CONF_THR = 0.4
MIN_OBJ_AREA_FRAC = 0.0005
MAX_OBJ_AREA_FRAC = 0.2
```

#### Переменные окружения
```
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password123
POSTGRES_DB=abandoned_db
POSTGRES_HOST=db
POSTGRES_PORT=5432
RTSP_URL=video.mp4
BACKEND_URL=http://backend:8000
```

### Архитектура

```
┌─────────────────┐      ┌──────────────┐      ┌─────────────┐
│   ML Service    │─────▶│   Backend    │─────▶│ PostgreSQL  │
│  (YOLOv11 +     │ HTTP │  (FastAPI)   │ SQL  │             │
│   ByteTrack)    │      │              │      │             │
└─────────────────┘      └──────────────┘      └─────────────┘
        │                        │
    Video Input            REST API
  (RTSP/File)         (Events CRUD)
```

### API Endpoints

- `GET /api/events` - Список всех событий
- `POST /api/events` - Создать событие (от ML)
- `PUT /api/events/{id}/status` - Обновить статус
- `GET /docs` - Swagger документация

### Датасет

- Используется pretrained модель на COCO dataset
- Релевантные классы:
  - person (ID: 0)
  - backpack (ID: 24)
  - handbag (ID: 26)
  - suitcase (ID: 28)

### Метрики

Планируемые метрики для оценки:
- **Детекция**: mAP@0.5, F1 Score
- **Трекинг**: MOTA, IDF1

## [Планируется]

### v1.1.0
- [ ] Веб-интерфейс для мониторинга событий
- [ ] GPU поддержка (CUDA)
- [ ] Экспорт событий в CSV/JSON
- [ ] Фильтрация событий по дате/классу

### v1.2.0
- [ ] Поддержка нескольких камер
- [ ] Real-time уведомления (WebSocket)
- [ ] Telegram/Email интеграция
- [ ] Дообучение модели на кастомных данных

### v2.0.0
- [ ] Кластеризация событий
- [ ] Аналитика и дашборды
- [ ] Интеграция с системами безопасности
- [ ] Распознавание лиц владельцев (опционально)

## Известные проблемы

1. **Ограничение памяти**: При обработке высокого разрешения (4K) возможны проблемы с RAM
   - Решение: Уменьшите разрешение или используйте GPU

2. **Зацикливание видео**: В демо-режиме видео зацикливается
   - Решение: Для production используйте RTSP поток

3. **Первый запуск медленный**: Загрузка модели YOLO (~6MB)
   - Решение: Дождитесь завершения первой загрузки

4. **База данных растет**: Изображения Base64 занимают место
   - Решение: Периодически очищайте старые события или храните только пути к файлам

## Зависимости

### Backend
- fastapi==0.104.1
- uvicorn[standard]==0.24.0
- sqlalchemy==2.0.23
- psycopg2-binary==2.9.9
- pydantic==2.5.2
- python-dotenv==1.0.0
- requests==2.31.0

### ML Service
- ultralytics==8.3.34
- opencv-python-headless==4.8.1.78
- requests==2.31.0
- numpy==1.26.2

## Лицензия

MIT License - см. LICENSE файл

---

**Формат версий**: [MAJOR.MINOR.PATCH]
- MAJOR: Несовместимые изменения API
- MINOR: Новая функциональность (обратно совместимо)
- PATCH: Исправления ошибок

