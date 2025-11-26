@echo off
REM Скрипт быстрого запуска для Windows

echo 🚀 Запуск системы детекции оставленных объектов...
echo.

REM Проверка Docker
docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker не установлен. Установите Docker Desktop: https://docs.docker.com/desktop/windows/install/
    pause
    exit /b 1
)

REM Проверка .env файла
if not exist .env (
    echo ⚠️  Файл .env не найден. Создаем из шаблона...
    if exist .env.example (
        copy .env.example .env
        echo ✅ Файл .env создан. Отредактируйте его при необходимости.
    ) else (
        echo ❌ Файл .env.example не найден!
        pause
        exit /b 1
    )
)

echo 📦 Сборка Docker образов...
docker-compose build

echo.
echo 🎬 Запуск сервисов...
docker-compose up -d

echo.
echo ⏳ Ожидание готовности сервисов...
timeout /t 10 /nobreak >nul

echo.
echo ✅ Система запущена!
echo.
echo 📍 Доступные endpoints:
echo    - API документация: http://localhost:8000/docs
echo    - Список событий:    http://localhost:8000/api/events
echo.
echo 📊 Статус сервисов:
docker-compose ps

echo.
echo 📝 Просмотр логов:
echo    docker-compose logs -f
echo.
echo 🛑 Остановка системы:
echo    docker-compose down
echo.
pause

