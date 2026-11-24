import os
import psycopg

from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

def get_connection():
    return psycopg.connect(DATABASE_URL)

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                trade_date DATE NOT NULL,
                pair TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0 AND duration_minutes <= 1440),
                risk_pct NUMERIC NOT NULL CHECK (risk_pct > 0 AND risk_pct <= 100),
                net_pnl NUMERIC NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)
        """)

def create_user(username: str, password_hash: str):
    with get_connection() as conn:
        row = conn.execute(
            """
            INSERT INTO users (username, password_hash)
            VALUES (%s, %s)
            RETURNING id, username, created_at
            """,
            (username, password_hash),
        ).fetchone()
    return row

def get_user_by_username(username: str):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, username, password_hash
            FROM users
            WHERE username = %s
            """,
            (username,),
        ).fetchone()
    return row

def create_session(user_id: int, trade_date, pair: str, duration_minutes: int, risk_pct, net_pnl):
    with get_connection() as conn:
        row = conn.execute(
            """
            INSERT INTO sessions (user_id, trade_date, pair, duration_minutes, risk_pct, net_pnl)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id, user_id, trade_date, pair, duration_minutes, risk_pct, net_pnl, created_at
            """,
            (user_id, trade_date, pair, duration_minutes, risk_pct, net_pnl),
        ).fetchone()
    return row

def list_sessions(user_id: int):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, user_id, trade_date, pair, duration_minutes, risk_pct, net_pnl, created_at
            FROM sessions
            WHERE user_id = %s
            ORDER BY trade_date DESC, id DESC
            """,
            (user_id,),
        ).fetchall()
    return row

def get_session(user_id: int, session_id: int):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, user_id, trade_date, pair, duration_minutes, risk_pct, net_pnl, created_at
            FROM sessions
            WHERE id = %s AND user_id = %s
            """,
            (session_id, user_id),
        ).fetchone()
    return row

def get_summary(user_id: int):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                COALESCE(SUM(net_pnl), 0),
                COUNT(*),
                COUNT(*) FILTER (WHERE net_pnl > 0)
            FROM sessions
            WHERE user_id = %s
            """,
            (user_id,),
        ).fetchone()
    return row

