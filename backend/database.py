import sqlite3

DB_NAME = "running.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            athlete_id TEXT PRIMARY KEY,
            fullname TEXT,
            access_token TEXT,
            refresh_token TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            athlete_id TEXT NOT NULL,
            strava_id TEXT,
            run_date TEXT NOT NULL,
            distance_km REAL NOT NULL,
            duration_min REAL NOT NULL,
            pace REAL NOT NULL,
            notes TEXT,
            UNIQUE(athlete_id, strava_id)
        )
    """)
    conn.commit()
    conn.close()

def upsert_user(athlete_id: str, fullname: str, access_token: str, refresh_token: str):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (athlete_id, fullname, access_token, refresh_token)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(athlete_id) DO UPDATE SET
            fullname=excluded.fullname,
            access_token=excluded.access_token,
            refresh_token=excluded.refresh_token
    """, (athlete_id, fullname, access_token, refresh_token))
    conn.commit()
    conn.close()

def get_user(athlete_id: str):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE athlete_id = ?", (athlete_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def add_run(athlete_id: str, run_date: str, distance_km: float, duration_min: float, notes: str = "", strava_id: str = None):
    pace = round(duration_min / distance_km, 2) if distance_km > 0 else 0
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO runs (athlete_id, strava_id, run_date, distance_km, duration_min, pace, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (athlete_id, strava_id, run_date, distance_km, duration_min, pace, notes)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_runs_by_user(athlete_id: str):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM runs WHERE athlete_id = ? ORDER BY run_date DESC, id DESC", (athlete_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def delete_run(run_id: int, athlete_id: str):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM runs WHERE id = ? AND athlete_id = ?", (run_id, athlete_id))
    conn.commit()
    conn.close()
