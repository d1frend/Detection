# Используем легкую версию Python 3.10
FROM python:3.10-slim

# Отключаем создание .pyc файлов и буферизацию вывода (чтобы логи виделись сразу)
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Устанавливаем рабочую директорию внутри контейнера
WORKDIR /app

# Сначала копируем только файл зависимостей (для кэширования Docker слоев)
COPY requirements.txt .

# Устанавливаем зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь остальной код из папки backend внутрь контейнера
COPY . .

# Открываем порт 8000 (информативно)
EXPOSE 8000