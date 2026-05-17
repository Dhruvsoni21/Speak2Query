# config.py

import os
from dotenv import load_dotenv

load_dotenv("key2.env")  

SECRET_KEY = os.urandom(24)

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root@123',
    'database': 'speak2query',
    'auth_plugin': 'mysql_native_password'
}

HF_API_TOKEN = os.getenv("HUGGINGFACE_API_KEY")
