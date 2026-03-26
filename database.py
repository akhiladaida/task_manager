import psycopg2
import psycopg2.extras
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", 5432),
        dbname=os.getenv("DB_NAME", "taskmanager"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )
def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT,
            due_date TIMESTAMP,
            priority TEXT DEFAULT 'medium',
            reminder_at TIMESTAMP,
            reminder_sent BOOLEAN DEFAULT FALSE,
            completed BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
    """)
    conn.commit()
    cur.close()
    conn.close()
def db_add_task(title, description=None, due_date=None, priority="medium", reminder_at=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO tasks (title, description, due_date, priority, reminder_at)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
        """,
        (title, description, due_date, priority, reminder_at),
    )
    task_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return task_id


def db_list_tasks(filter_by="all"):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    if filter_by == "today":
        cur.execute("""
            SELECT * FROM tasks
            WHERE completed = FALSE
            AND due_date::date = CURRENT_DATE
            ORDER BY priority DESC, due_date ASC
        """)
    elif filter_by == "overdue":
        cur.execute("""
            SELECT * FROM tasks
            WHERE completed = FALSE
            AND due_date < NOW()
            ORDER BY due_date ASC
        """)
    elif filter_by == "high_priority":
        cur.execute("""
            SELECT * FROM tasks
            WHERE completed = FALSE AND priority = 'high'
            ORDER BY due_date ASC
        """)
    else:
        cur.execute("""
            SELECT * FROM tasks
            WHERE completed = FALSE
            ORDER BY
                CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                due_date ASC NULLS LAST
        """)

    tasks = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(t) for t in tasks]

def db_get_all_tasks():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""
        SELECT * FROM tasks
        ORDER BY completed ASC,
                 CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                 due_date ASC NULLS LAST
    """)
    tasks = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(t) for t in tasks]


def db_complete_task(task_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE tasks SET completed = TRUE WHERE id = %s RETURNING title",
        (task_id,)
    )
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return row[0] if row else None


def db_delete_task(task_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM tasks WHERE id = %s RETURNING title",
        (task_id,)
    )
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return row[0] if row else None


def db_update_priority(task_id, priority):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE tasks SET priority = %s WHERE id = %s RETURNING title",
        (priority, task_id),
    )
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return row[0] if row else None


def db_set_reminder(task_id, reminder_at):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE tasks SET reminder_at = %s, reminder_sent = FALSE WHERE id = %s RETURNING title",
        (reminder_at, task_id),
    )
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return row[0] if row else None


def db_get_pending_reminders():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""
        SELECT * FROM tasks
        WHERE reminder_at <= NOW()
          AND reminder_sent = FALSE
          AND completed = FALSE
    """)
    tasks = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(t) for t in tasks]


def db_mark_reminder_sent(task_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE tasks SET reminder_sent = TRUE WHERE id = %s",
        (task_id,)
    )
    conn.commit()
    cur.close()
    conn.close()


def db_get_setting(key):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key = %s", (key,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row[0] if row else None


def db_save_setting(key, value):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO settings (key, value)
        VALUES (%s, %s)
        ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
    """, (key, value))
    conn.commit()
    cur.close()
    conn.close()