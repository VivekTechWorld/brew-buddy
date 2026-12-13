"""Create the MySQL database named in .env (MYSQL_DATABASE) if it doesn't exist.

Usage (from support_tool/): python create_db.py
"""

import os
from pathlib import Path

import MySQLdb
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

name = os.getenv("MYSQL_DATABASE", "daily_brew")
if not name.replace("_", "").isalnum():
    raise SystemExit(f"Unsafe database name: {name!r}")

conn = MySQLdb.connect(host=os.getenv("MYSQL_HOST", "127.0.0.1"),
                       port=int(os.getenv("MYSQL_PORT", "3306")),
                       user=os.getenv("MYSQL_USER", "root"),
                       passwd=os.getenv("MYSQL_PASSWORD", ""))
cur = conn.cursor()
cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
cur.execute("SELECT VERSION()")
print(f"Database '{name}' ready on MySQL {cur.fetchone()[0]}")
conn.close()
