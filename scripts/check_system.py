#!/usr/bin/env python3
"""
Скрипт проверки системных требований перед запуском
"""
import subprocess
import sys
import os

def check_docker():
    """Проверка Docker"""
    try:
        result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Docker установлен: {result.stdout.strip()}")
            return True
        else:
            print("❌ Docker не найден")
            return False
    except FileNotFoundError:
        print("❌ Docker не установлен")
        return False

def check_docker_compose():
    """Проверка Docker Compose"""
    try:
        # Попробуем docker compose (новая версия)
        result = subprocess.run(['docker', 'compose', 'version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Docker Compose установлен: {result.stdout.strip()}")
            return True
        
        # Попробуем docker-compose (старая версия)
        result = subprocess.run(['docker-compose', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Docker Compose установлен: {result.stdout.strip()}")
            return True
        
        print("❌ Docker Compose не найден")
        return False
    except FileNotFoundError:
        print("❌ Docker Compose не установлен")
        return False

def check_env_file():
    """Проверка .env файла"""
    env_path = ".env"
    if os.path.exists(env_path):
        print(f"✅ Файл .env существует")
        
        # Проверяем наличие обязательных переменных
        with open(env_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        required_vars = ['POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_DB']
        missing_vars = []
        
        for var in required_vars:
            if var not in content:
                missing_vars.append(var)
        
        if missing_vars:
            print(f"⚠️  Отсутствуют переменные в .env: {', '.join(missing_vars)}")
            return False
        else:
            print(f"✅ Все необходимые переменные присутствуют в .env")
            return True
    else:
        print(f"❌ Файл .env не найден")
        print(f"💡 Скопируйте .env.example в .env: cp .env.example .env")
        return False

def check_ports():
    """Проверка доступности портов"""
    import socket
    
    ports_to_check = {
        5432: "PostgreSQL",
        8000: "Backend API"
    }
    
    all_free = True
    for port, service in ports_to_check.items():
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('127.0.0.1', port))
        sock.close()
        
        if result == 0:
            print(f"⚠️  Порт {port} ({service}) уже занят")
            all_free = False
        else:
            print(f"✅ Порт {port} ({service}) свободен")
    
    return all_free

def main():
    print("🔍 Проверка системных требований...\n")
    
    checks = [
        ("Docker", check_docker()),
        ("Docker Compose", check_docker_compose()),
        ("Файл .env", check_env_file()),
        ("Порты", check_ports())
    ]
    
    print("\n" + "="*50)
    print("РЕЗУЛЬТАТЫ ПРОВЕРКИ:")
    print("="*50)
    
    all_passed = all(result for _, result in checks)
    
    if all_passed:
        print("\n✅ Все проверки пройдены! Система готова к запуску.")
        print("\n🚀 Запустите систему командой:")
        print("   docker-compose up --build")
        return 0
    else:
        print("\n❌ Некоторые проверки не пройдены. Исправьте ошибки выше.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

