import logging
import sqlite3
import os
import re
#from pathlib import Path

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  
#BASE_DIR = BASE_DIR[:-4]
#BASE_DIR = Path(__file__).resolve().parents[1] 
LOG_DIR = os.path.join(BASE_DIR, "loggs")
os.makedirs(LOG_DIR, exist_ok=True)  

print((LOG_DIR))
print(type(LOG_DIR))
print()

LOG_FILENAME = os.path.join(LOG_DIR, "yandexgptbot.log")

print(LOG_FILENAME)
print()

DB_FILENAME = os.path.join(LOG_DIR, "requests.db")

# LOG_FILENAME = "yandexgptbot.log"
# DB_FILENAME = "requests.db"

def setup_logger():
    logger = logging.getLogger("YandexGPTBot")
    logger.setLevel(logging.INFO)
    if not logger.hasHandlers():
        file_handler = logging.FileHandler(LOG_FILENAME, encoding="utf-8")
        stream_handler = logging.StreamHandler()
        fmt = logging.Formatter("%(asctime)s | %(name)s | %(levelname)s | %(message)s")
        file_handler.setFormatter(fmt)
        stream_handler.setFormatter(fmt)
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)
    return logger

logger = setup_logger()

def init_db():
    if not os.path.exists(DB_FILENAME):
        conn = sqlite3.connect(DB_FILENAME)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                user_id INTEGER,
                user_message TEXT,
                history TEXT,
                is_malicious INTEGER,
                rag_context TEXT,
                gpt_response TEXT,
                status TEXT
            )
        ''')
        conn.commit()
        conn.close()

def sanitize(input_str):
    """
    Убирает потенциально опасные управляющие и невидимые символы.
    Оставляет стандартные видимые символы и простые пробелы.
    Удаляет \x00-\x08, \x0b-\x0c, \x0e-\x1f, DEL, и явные подсказки SQL.
    """
    if not isinstance(input_str, str):
        return input_str
    # Явная простая защита: удаляем опасные или невидимые коды
    clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]+", "", input_str)

    block_patterns = [
        r";",                      # точка с запятой вне запроса
        r"--",                     # SQL комментарии
        r"/\*",                    # SQL комментарии
        r"(DROP|ALTER|DELETE|INSERT|UPDATE|REPLACE)\s",  # опасные команды
        r"(UNION\s+SELECT)\s",     # попытки инъекций через объединения
    ]
    for pat in block_patterns:
        clean = re.sub(pat, "", clean, flags=re.IGNORECASE)
    return clean.strip()

def save_request_to_db(
        timestamp, user_id, user_message, history, is_malicious,
        rag_context, gpt_response, status
):
    # Фильтруем только пользовательский ввод (user_message, history, rag_context) и gpt_response
    # Остальные поля (user_id, is_malicious, статус) безопасны по типу.
    user_message = sanitize(user_message)
    history = sanitize(history)
    rag_context = sanitize(rag_context)
    gpt_response = sanitize(gpt_response)
    status = sanitize(status)

    conn = sqlite3.connect(DB_FILENAME)
    c = conn.cursor()
    c.execute('''
        INSERT INTO requests (timestamp, user_id, user_message, history, is_malicious, rag_context, gpt_response, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        timestamp, user_id, user_message, history, int(is_malicious),
        rag_context, gpt_response, status
    ))
    conn.commit()
    conn.close()

init_db()
