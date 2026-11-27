"""Налаштування FileEncryptor: ліміт розміру файлу та параметри PostgreSQL з файлу .env.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

# Максимальний розмір файлу для зашифрування — 350 МіБ.
MAX_FILE_SIZE = 350 * 1024 * 1024

DB_PARAMS = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "fileencryptor"),
    "user": os.getenv("DB_USER", ""),
    "password": os.getenv("DB_PASSWORD", ""),
    "connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "3")),
}
