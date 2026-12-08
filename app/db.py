"""Lớp DB dùng chung cho SQLite (local/test) và PostgreSQL (thu dữ liệu thật).

- Không lưu tên, email, IP. Hội thoại đầy đủ (SimulationRun JSON) nằm trong bảng `runs`,
  nên chỉ cần sao lưu một chỗ là đủ (không còn file rời trên ổ đĩa).
- Chọn backend: DATABASE_URL / NCKH_DATABASE_URL bắt đầu bằng postgres:// hoặc postgresql://
  -> PostgreSQL (vd. Neon, Render Postgres). Ngược lại dùng SQLite tại đường dẫn truyền vào.
- SQL trong code viết theo cú pháp chung cho cả hai (placeholder `?`, ON CONFLICT ...);
  với Postgres, `?` được đổi thành `%s`.
"""
import json
import sqlite3
import threading
import time
from pathlib import Path

# Kiểu DOUBLE PRECISION / INTEGER / TEXT chạy được trên cả SQLite và Postgres.
SCHEMA = [
    """CREATE TABLE IF NOT EXISTS run_config (
  config_hash TEXT PRIMARY KEY, config_json TEXT NOT NULL, created_at DOUBLE PRECISION NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS participants (
  code TEXT PRIMARY KEY, idx INTEGER NOT NULL UNIQUE, created_at DOUBLE PRECISION NOT NULL,
  consent_at DOUBLE PRECISION, consent_version TEXT, survey_json TEXT,
  finished_at DOUBLE PRECISION, withdrawn_at DOUBLE PRECISION, paid_at DOUBLE PRECISION, note TEXT)""",
    """CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY, participant TEXT NOT NULL, config_hash TEXT NOT NULL,
  domain TEXT NOT NULL, task_id TEXT NOT NULL, position INTEGER NOT NULL,
  is_practice INTEGER NOT NULL, typing_condition TEXT NOT NULL,
  started_at DOUBLE PRECISION, ended_at DOUBLE PRECISION, end_reason TEXT, n_user_turns INTEGER DEFAULT 0,
  reward DOUBLE PRECISION, agent_cost DOUBLE PRECISION, prompt_tokens INTEGER, completion_tokens INTEGER,
  agent_llm TEXT, run_path TEXT, error TEXT)""",
    """CREATE TABLE IF NOT EXISTS turns (
  session_id TEXT NOT NULL, turn INTEGER NOT NULL, sent_at DOUBLE PRECISION NOT NULL,
  n_chars INTEGER, diacritic_ratio DOUBLE PRECISION, compose_ms INTEGER, n_deletes INTEGER,
  n_paste_blocked INTEGER, agent_latency_ms INTEGER, agent_cost DOUBLE PRECISION,
  PRIMARY KEY (session_id, turn))""",
    """CREATE TABLE IF NOT EXISTS post_task (
  session_id TEXT PRIMARY KEY, answers_json TEXT NOT NULL, created_at DOUBLE PRECISION NOT NULL)""",
    # status: 'partial' (cập nhật sau mỗi lượt, giữ được dữ liệu khi server restart) | 'final'
    """CREATE TABLE IF NOT EXISTS runs (
  session_id TEXT PRIMARY KEY, status TEXT NOT NULL, run_json TEXT NOT NULL,
  updated_at DOUBLE PRECISION NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS idx_sessions_participant ON sessions (participant)",
]

# Cột thêm sau bản đầu: tự bổ sung khi mở DB cũ (ALTER TABLE ADD COLUMN).
MIGRATIONS = {
    "participants": {"paid_at": "DOUBLE PRECISION", "note": "TEXT"},
    "sessions": {"prompt_tokens": "INTEGER", "completion_tokens": "INTEGER", "agent_llm": "TEXT"},
    "turns": {"agent_cost": "DOUBLE PRECISION"},
}


def is_postgres_url(url: str | None) -> bool:
    return bool(url) and url.split("://", 1)[0] in ("postgres", "postgresql")


class DB:
    def __init__(self, target: str | Path):
        target = str(target)
        self.kind = "postgres" if is_postgres_url(target) else "sqlite"
        self._lock = threading.Lock()
        if self.kind == "postgres":
            from psycopg.rows import dict_row
            from psycopg_pool import ConnectionPool

            # check_connection: Neon/Render có thể cắt kết nối rỗi (scale-to-zero) -> kiểm trước khi dùng
            self._pool = ConnectionPool(target, min_size=1, max_size=4, open=True,
                                        kwargs={"row_factory": dict_row, "autocommit": True},
                                        check=ConnectionPool.check_connection)
        else:
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(target, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
        for stmt in SCHEMA:
            self.exec(stmt)
        self._migrate()

    # ---- thực thi ----
    def _sql(self, sql: str) -> str:
        return sql.replace("%", "%%").replace("?", "%s") if self.kind == "postgres" else sql

    def _run(self, sql, args, fetch):
        if self.kind == "postgres":
            with self._pool.connection() as conn:
                cur = conn.execute(self._sql(sql), args)
                if fetch == "one":
                    return cur.fetchone()
                if fetch == "all":
                    return cur.fetchall()
                return cur.rowcount
        with self._lock:
            cur = self._conn.execute(sql, args)
            if fetch == "one":
                r = cur.fetchone()
                return dict(r) if r else None
            if fetch == "all":
                return [dict(r) for r in cur.fetchall()]
            self._conn.commit()
            return cur.rowcount

    def exec(self, sql, args=()):
        return self._run(sql, tuple(args), None)

    def one(self, sql, args=()):
        r = self._run(sql, tuple(args), "one")
        return dict(r) if r else None

    def all(self, sql, args=()):
        return [dict(r) for r in self._run(sql, tuple(args), "all")]

    def upsert(self, table: str, row: dict, pk: list[str], update: bool = True):
        cols = list(row)
        upd = [c for c in cols if c not in pk] if update else []
        sql = (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) "
               f"ON CONFLICT ({', '.join(pk)}) DO "
               + ("UPDATE SET " + ", ".join(f"{c}=excluded.{c}" for c in upd) if upd else "NOTHING"))
        self.exec(sql, [row[c] for c in cols])

    def _columns(self, table: str) -> set[str]:
        if self.kind == "postgres":
            rows = self.all("SELECT column_name AS name FROM information_schema.columns WHERE table_name=?",
                            (table,))
        else:
            rows = self.all(f"PRAGMA table_info({table})")
        return {r["name"] for r in rows}

    def _migrate(self):
        for table, cols in MIGRATIONS.items():
            have = self._columns(table)
            for c, typ in cols.items():
                if c not in have:
                    self.exec(f"ALTER TABLE {table} ADD COLUMN {c} {typ}")

    # ---- tiện ích ----
    def save_config(self, h, cfg):
        self.upsert("run_config", {"config_hash": h, "config_json": json.dumps(cfg, ensure_ascii=False, sort_keys=True),
                                   "created_at": time.time()}, ["config_hash"], update=False)

    def save_run(self, sid: str, status: str, run_json: str):
        self.upsert("runs", {"session_id": sid, "status": status, "run_json": run_json,
                             "updated_at": time.time()}, ["session_id"])

    def close(self):
        if self.kind == "postgres":
            self._pool.close()
        else:
            self._conn.close()
