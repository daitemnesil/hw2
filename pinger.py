import json
import os
import sys
import time
import logging
from datetime import datetime
import psycopg2
from psycopg2 import Error

def setup_logging(log_file=None):
    logger = logging.getLogger('postgres_pinger')
    logger.setLevel(logging.INFO)
    
    # Формат для логов
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # Обратчик для stdout
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(logging.INFO)
    stdout_handler.setFormatter(formatter)
    stdout_handler.addFilter(lambda record: record.levelno <= logging.INFO)
    
    # Обратчик для stderr
    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setLevel(logging.WARNING)
    stderr_handler.setFormatter(formatter)
    
    logger.addHandler(stdout_handler)
    logger.addHandler(stderr_handler)
    
    # Дополнительный обратчик для файла
    if log_file:
        # Создаем директорию если не существует
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

def get_postgres_version(connection_params):
    """Получить версию PostgreSQL"""
    connection = None
    try:
        connection = psycopg2.connect(**connection_params)
        cursor = connection.cursor()
        
        cursor.execute("SELECT version();")
        result = cursor.fetchone()
        
        cursor.close()
        connection.close()
        
        return result[0] if result else "Неизвестный ответ"
        
    except (Exception, Error) as error:
        if connection:
            connection.close()
        raise error

def main():
    # Чтение переменных окружения
    interval_minutes = int(os.getenv('PING_INTERVAL', '5'))
    username = os.getenv('DB_USERNAME')
    password = os.getenv('DB_PASSWORD')
    log_file = os.getenv('LOG_FILE')
    
    if not username or not password:
        print("Ошибка: DB_USERNAME и DB_PASSWORD должны быть установлены", file=sys.stderr)
        sys.exit(1)
    
    # Настройка логирования
    logger = setup_logging(log_file)
    
    # Чтение конфигурации из файла
    try:
        with open('/app/config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
    except FileNotFoundError:
        logger.error("Файл config.json не найден")
        sys.exit(1)
    except json.JSONDecodeError:
        logger.error("Ошибка парсинга config.json")
        sys.exit(1)
    
    # Параметры подключения
    connection_params = {
        'host': config.get('host'),
        'port': config.get('port'),
        'database': config.get('database', 'postgres'),
        'user': username,
        'password': password,
        'sslmode': config.get('sslmode', 'prefer'),
        'options': config.get('options', ''),
        'connect_timeout': 30
    }
    
    logger.info(f"Сервис мониторинга PostgreSQL запущен. Интервал: {interval_minutes} минут")
    logger.info("Ожидание запуска PostgreSQL (30 секунд)...")
    time.sleep(30)

    # Основной цикл
    while True:
        try:
            start_time = time.time()
            version = get_postgres_version(connection_params)
            
            # Проверка на типичный ответ
            if "PostgreSQL" in version:
                logger.info(f"Успешное подключение. Версия: {version}")
            else:
                logger.info(f"Нестандартный ответ от БД: {version}")
                
        except Error as error:
            logger.error(f"Ошибка подключения к БД: {error}")
        except Exception as error:
            logger.error(f"Неожиданная ошибка: {error}")
        
        # Ожидание следующей проверки
        sleep_time = interval_minutes * 60 - (time.time() - start_time)
        if sleep_time > 0:
            time.sleep(sleep_time)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nСервис остановлен", file=sys.stderr)
        sys.exit(0)
    except Exception as e:
        print(f"Критическая ошибка: {e}", file=sys.stderr)
        sys.exit(1)