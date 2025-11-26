.PHONY: help build up down restart logs clean check-system

help: ## Показать эту справку
	@echo "Доступные команды:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

build: ## Собрать Docker образы
	docker-compose build

up: ## Запустить все сервисы
	docker-compose up

up-d: ## Запустить все сервисы в фоновом режиме
	docker-compose up -d

down: ## Остановить все сервисы
	docker-compose down

down-v: ## Остановить все сервисы и удалить volumes
	docker-compose down -v

restart: ## Перезапустить все сервисы
	docker-compose restart

logs: ## Показать логи всех сервисов
	docker-compose logs -f

logs-ml: ## Показать логи ML сервиса
	docker-compose logs -f ml_service

logs-backend: ## Показать логи Backend
	docker-compose logs -f backend

logs-db: ## Показать логи БД
	docker-compose logs -f db

clean: down ## Полная очистка (остановка + удаление volumes)
	docker-compose down -v
	docker system prune -f

check-system: ## Проверить системные требования
	python scripts/check_system.py

ps: ## Показать статус контейнеров
	docker-compose ps

shell-backend: ## Открыть shell в backend контейнере
	docker-compose exec backend /bin/bash

shell-ml: ## Открыть shell в ml_service контейнере
	docker-compose exec ml_service /bin/bash

db-shell: ## Открыть psql в базе данных
	docker-compose exec db psql -U $(POSTGRES_USER) -d $(POSTGRES_DB)

