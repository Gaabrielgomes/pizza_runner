from __future__ import annotations
import os
import hashlib
import hmac
import secrets
from dotenv import load_dotenv
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

try:
    import psycopg2
    import psycopg2.extras
    _PG_AVAILABLE = True
except ImportError:
    _PG_AVAILABLE = False

load_dotenv()

def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default)


DB_CONFIG = {
    "host":     _env("DB_HOST",     "localhost"),
    "port":     int(_env("DB_PORT", "5432")),
    "dbname":   _env("DB_NAME",     "pizza_runner"),
    "user":     _env("DB_USER",     "postgres"),
    "password": _env("DB_PASSWORD", ""),
}

def _load_dotenv() -> None:
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip())

_load_dotenv()


@dataclass
class UserRecord:
    id:         int
    username:   str
    created_at: Any


@dataclass
class ScoreRecord:
    id:           int
    user_id:      int
    score:        int
    time_seconds: float
    created_at:   Any


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    h    = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 260_000)
    return f"pbkdf2$sha256${salt}${h.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        scheme, algo, salt, hash_hex = stored.split("$")
    except ValueError:
        return False
    h = hashlib.pbkdf2_hmac(algo, password.encode(), salt.encode(), 260_000)
    return hmac.compare_digest(h.hex(), hash_hex)


class Database:

    def __init__(self, conn):
        self._conn = conn

    @classmethod
    def connect(cls, config: dict = DB_CONFIG) -> "Database":
        if not _PG_AVAILABLE:
            raise RuntimeError(
                "psycopg2 is not installed. Run: pip install psycopg2-binary"
            )
        conn = psycopg2.connect(**config)
        conn.autocommit = False
        db = cls(conn)
        db._ensure_schema()
        return db

    @classmethod
    def try_connect(cls, config: dict = DB_CONFIG) -> Optional["Database"]:
        try:
            return cls.connect(config)
        except Exception:
            return None

    def _ensure_schema(self) -> None:
        with self._conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id            SERIAL PRIMARY KEY,
                    username      VARCHAR(60) UNIQUE NOT NULL,
                    password_hash TEXT        NOT NULL,
                    created_at    TIMESTAMPTZ DEFAULT NOW()
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS game_scores (
                    id           SERIAL PRIMARY KEY,
                    user_id      INTEGER     NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    score        INTEGER     NOT NULL,
                    time_seconds REAL        NOT NULL,
                    created_at   TIMESTAMPTZ DEFAULT NOW()
                );
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_scores_user
                    ON game_scores(user_id);
            """)
        self._conn.commit()


    def register(self, username: str, password: str) -> UserRecord:
        username = username.strip()
        if len(username) < 3:
            raise ValueError("Username must be at least 3 characters.")
        if len(password) < 4:
            raise ValueError("Password must be at least 4 characters.")

        pw_hash = _hash_password(password)
        try:
            with self._conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (username, password_hash) "
                    "VALUES (%s, %s) RETURNING id, username, created_at",
                    (username, pw_hash),
                )
                row = cur.fetchone()
            self._conn.commit()
            return UserRecord(id=row[0], username=row[1], created_at=row[2])
        except psycopg2.errors.UniqueViolation:
            self._conn.rollback()
            raise ValueError(f"Username '{username}' is already taken.")

    def login(self, username: str, password: str) -> Optional[UserRecord]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password_hash, created_at "
                "FROM users WHERE username = %s",
                (username.strip(),),
            )
            row = cur.fetchone()

        if row is None:
            return None
        if not _verify_password(password, row[2]):
            return None
        return UserRecord(id=row[0], username=row[1], created_at=row[3])

    def get_user(self, user_id: int) -> Optional[UserRecord]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, created_at FROM users WHERE id = %s",
                (user_id,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return UserRecord(id=row[0], username=row[1], created_at=row[2])


    def save_score(self, user_id: int, score: int, time_seconds: float) -> ScoreRecord:
        with self._conn.cursor() as cur:
            cur.execute(
                "INSERT INTO game_scores (user_id, score, time_seconds) "
                "VALUES (%s, %s, %s) RETURNING id, user_id, score, time_seconds, created_at",
                (user_id, score, time_seconds),
            )
            row = cur.fetchone()
        self._conn.commit()
        return ScoreRecord(
            id=row[0], user_id=row[1], score=row[2],
            time_seconds=row[3], created_at=row[4],
        )

    def best_score(self, user_id: int) -> Optional[ScoreRecord]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT id, user_id, score, time_seconds, created_at "
                "FROM game_scores WHERE user_id = %s "
                "ORDER BY score DESC, time_seconds ASC LIMIT 1",
                (user_id,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return ScoreRecord(id=row[0], user_id=row[1], score=row[2],
                           time_seconds=row[3], created_at=row[4])

    def best_time(self, user_id: int) -> Optional[float]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT MIN(time_seconds) FROM game_scores WHERE user_id = %s",
                (user_id,),
            )
            row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else None

    def leaderboard(self, limit: int = 10) -> List[Dict]:
        with self._conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT u.username,
                       MAX(s.score)        AS best_score,
                       MIN(s.time_seconds) AS best_time
                FROM game_scores s
                JOIN users u ON u.id = s.user_id
                GROUP BY u.username
                ORDER BY best_score DESC, best_time ASC
                LIMIT %s
            """, (limit,))
            return [dict(r) for r in cur.fetchall()]

    def user_history(self, user_id: int, limit: int = 20) -> List[ScoreRecord]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT id, user_id, score, time_seconds, created_at "
                "FROM game_scores WHERE user_id = %s "
                "ORDER BY created_at DESC LIMIT %s",
                (user_id, limit),
            )
            return [
                ScoreRecord(id=r[0], user_id=r[1], score=r[2],
                            time_seconds=r[3], created_at=r[4])
                for r in cur.fetchall()
            ]


    def close(self) -> None:
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
