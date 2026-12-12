
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "healthmemory.db"


def get_connection():

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def init_db():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT NOT NULL,
                medicine_name TEXT NOT NULL,
                dose TEXT,
                reminder_time TEXT NOT NULL,
                enabled INTEGER DEFAULT 1
            )
        """)


def add_reminder(chat_id, name, dose, reminder_time):

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO reminders
            (chat_id, medicine_name, dose, reminder_time)
            VALUES (?, ?, ?, ?)
        """, (
            str(chat_id),
            name,
            dose,
            reminder_time
        ))

        return cursor.lastrowid


def get_all_reminders():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM reminders
            WHERE enabled = 1
        """).fetchall()

        return [dict(row) for row in rows]


def get_user_reminders(chat_id):

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM reminders
            WHERE chat_id = ? AND enabled = 1
        """, (str(chat_id),)).fetchall()

        return [dict(row) for row in rows]


def delete_user_reminders(chat_id):

    with get_connection() as conn:

        conn.execute("""
            DELETE FROM reminders
            WHERE chat_id = ?
        """, (str(chat_id),))
