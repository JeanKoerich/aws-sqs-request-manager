import os
import sqlite3
from datetime import datetime, timezone

DATABASE_PATH = os.getenv("DATABASE_PATH", "/app/data/mensagens.db")


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS mensagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sqs_message_id TEXT NOT NULL UNIQUE,
                nome TEXT NOT NULL,
                mensagem TEXT NOT NULL,
                recebido_em TEXT NOT NULL
            )
            """
        )
        connection.commit()


def save_message(sqs_message_id: str, nome: str, mensagem: str):
    recebido_em = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO mensagens (
                sqs_message_id,
                nome,
                mensagem,
                recebido_em
            )
            VALUES (?, ?, ?, ?)
            """,
            (sqs_message_id, nome, mensagem, recebido_em),
        )
        connection.commit()


def list_messages():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, nome, mensagem, recebido_em
            FROM mensagens
            ORDER BY id DESC
            LIMIT 100
            """
        ).fetchall()

    return [dict(row) for row in rows]
