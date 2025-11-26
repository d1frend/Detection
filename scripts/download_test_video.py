#!/usr/bin/env python3
"""
Скрипт для загрузки тестового видео
Можно использовать для демонстрации системы
"""
import os
import sys
import urllib.request

# Пример открытого видео для тестирования (замените на свой URL)
TEST_VIDEO_URL = "https://github.com/intel-iot-devkit/sample-videos/raw/master/person-bicycle-car-detection.mp4"
OUTPUT_PATH = "ml_service/video.mp4"

def download_test_video():
    """Скачивает тестовое видео"""
    print(f"Загрузка тестового видео...")
    print(f"URL: {TEST_VIDEO_URL}")
    print(f"Путь сохранения: {OUTPUT_PATH}")
    
    try:
        # Создаем директорию если нужно
        os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
        
        # Скачиваем файл
        urllib.request.urlretrieve(TEST_VIDEO_URL, OUTPUT_PATH)
        
        file_size = os.path.getsize(OUTPUT_PATH)
        print(f"✅ Видео успешно загружено! Размер: {file_size / (1024*1024):.2f} MB")
        print(f"Теперь вы можете запустить: docker-compose up")
        
    except Exception as e:
        print(f"❌ Ошибка при загрузке видео: {e}")
        sys.exit(1)

if __name__ == "__main__":
    if os.path.exists(OUTPUT_PATH):
        response = input(f"Файл {OUTPUT_PATH} уже существует. Перезаписать? (y/n): ")
        if response.lower() != 'y':
            print("Отменено")
            sys.exit(0)
    
    download_test_video()

