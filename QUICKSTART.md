# 🚀 Быстрый старт - Система детекции оставленных объектов

## За 3 минуты до запуска

### Шаг 1: Подготовка (30 сек)

```bash
# Перейдите в директорию проекта
cd Detection

# Проверьте, что Docker запущен
docker --version
```

### Шаг 2: Настройка (30 сек)

**Windows (PowerShell):**
```powershell
# Файл .env уже создан, но вы можете отредактировать его
notepad .env
```

**Linux/Mac:**
```bash
# Файл .env уже создан, но вы можете отредактировать его
nano .env
```

**Что изменить в .env (опционально):**
- `POSTGRES_PASSWORD` - смените пароль БД
- `RTSP_URL` - укажите путь к видео или RTSP потоку

### Шаг 3: Запуск (2 минуты)

**Windows:**
```cmd
start.bat
```

**Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

**Или вручную:**
```bash
docker-compose up --build
```

### Шаг 4: Проверка

Откройте в браузере:
- **API Docs**: http://localhost:8000/docs
- **События**: http://localhost:8000/api/events

## ⚠️ Важно

### Если нет видеофайла

По умолчанию система ожидает файл `video.mp4` в директории `ml_service/`.

**Варианты:**

**A) Использовать тестовое видео из интернета:**
```bash
# В директории Detection выполните:
python scripts/download_test_video.py
```

**B) Использовать свое видео:**
1. Скопируйте ваш видеофайл в `ml_service/`
2. Переименуйте его в `video.mp4` или измените `RTSP_URL` в `.env`

**C) Использовать RTSP поток:**
1. Откройте `.env`
2. Измените: `RTSP_URL=rtsp://username:password@ip:port/stream`

## 📊 Что должно произойти

После запуска вы увидите в логах:

```
✅ abandoned_db       | database system is ready to accept connections
✅ abandoned_backend  | Uvicorn running on http://0.0.0.0:8000
✅ abandoned_ml       | 🚀 ML сервис запущен и обрабатывает видео...
```

## 🔍 Просмотр работы системы

### Логи ML сервиса (детекция)
```bash
docker-compose logs -f ml_service
```

Вы должны увидеть:
```
📡 Отправка события: backpack ID=42
✅ Событие успешно сохранено в БД
```

### Проверка событий через API

**В браузере:**
http://localhost:8000/api/events

**Через curl:**
```bash
curl http://localhost:8000/api/events
```

## 🛑 Остановка

```bash
docker-compose down
```

## ❓ Проблемы?

### "Не удалось открыть видео"

➡️ Добавьте видеофайл: см. раздел "Если нет видеофайла" выше

### "Порт уже занят"

➡️ Порты 5432 или 8000 используются другим приложением:

**Windows:**
```powershell
# Проверить, кто использует порт
Get-NetTCPConnection -LocalPort 8000
Get-NetTCPConnection -LocalPort 5432
```

**Linux/Mac:**
```bash
lsof -i :8000
lsof -i :5432
```

### "Docker не запускается"

➡️ Убедитесь, что Docker Desktop запущен (Windows/Mac)

### База данных не инициализируется

➡️ Удалите volumes и пересоздайте:
```bash
docker-compose down -v
docker-compose up --build
```

## 📚 Дальнейшие шаги

1. **Изучите API**: http://localhost:8000/docs
2. **Настройте параметры**: `ml_service/src/main.py`
3. **Интегрируйте Frontend**: используйте REST API
4. **Прочитайте полную документацию**: `README.md` и `README.ru.md`

## 🎯 Тестовый запрос

После запуска проверьте работу API:

```bash
# Получить список событий
curl http://localhost:8000/api/events

# Обновить статус события (ID=1)
curl -X PUT "http://localhost:8000/api/events/1/status?status=confirmed"
```

## 🎥 Демонстрация

Система автоматически:
1. ✅ Детектирует людей и объекты (сумки, рюкзаки, чемоданы)
2. ✅ Отслеживает их между кадрами
3. ✅ Определяет "владельца" каждого объекта
4. ✅ Фиксирует момент, когда объект оставлен
5. ✅ Отправляет событие в API с кадром-снимком

---

**🎉 Готово! Теперь у вас работает система детекции оставленных объектов!**

