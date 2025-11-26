#!/bin/bash
# Скрипт быстрого запуска системы детекции оставленных объектов

set -e

echo "🚀 Запуск системы детекции оставленных объектов..."
echo ""

# Проверка наличия Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker не установлен. Установите Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

# Проверка наличия Docker Compose
if ! docker compose version &> /dev/null && ! docker-compose --version &> /dev/null; then
    echo "❌ Docker Compose не установлен."
    exit 1
fi

# Проверка .env файла
if [ ! -f .env ]; then
    echo "⚠️  Файл .env не найден. Создаем из шаблона..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "✅ Файл .env создан. Отредактируйте его при необходимости."
    else
        echo "❌ Файл .env.example не найден!"
        exit 1
    fi
fi

echo "📦 Сборка Docker образов..."
if docker compose version &> /dev/null; then
    docker compose build
else
    docker-compose build
fi

echo ""
echo "🎬 Запуск сервисов..."
if docker compose version &> /dev/null; then
    docker compose up -d
else
    docker-compose up -d
fi

echo ""
echo "⏳ Ожидание готовности сервисов..."
sleep 10

echo ""
echo "✅ Система запущена!"
echo ""
echo "📍 Доступные endpoints:"
echo "   - API документация: http://localhost:8000/docs"
echo "   - Список событий:    http://localhost:8000/api/events"
echo ""
echo "📊 Проверка статуса:"
if docker compose version &> /dev/null; then
    docker compose ps
else
    docker-compose ps
fi

echo ""
echo "📝 Просмотр логов:"
echo "   docker-compose logs -f"
echo ""
echo "🛑 Остановка системы:"
echo "   docker-compose down"

