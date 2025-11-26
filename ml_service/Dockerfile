FROM python:3.10-slim

# Установка системных библиотек, необходимых для OpenCV и других зависимостей
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    wget \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Копируем зависимости и устанавливаем их
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Копируем код
COPY . .

# Создаем директорию для кэша моделей YOLO
RUN mkdir -p /root/.cache/ultralytics

# Запуск
CMD ["python", "src/main.py"]