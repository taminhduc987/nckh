"""SQLite (stdlib). Không lưu tên, email, IP. Hội thoại đầy đủ nằm ở file JSON."""
import json
import sqlite3
import threading
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS run_config (
  config_hash TEXT PRIMARY KEY, config_json TEXT NOT NULL, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS participants (
  code TEXT PRIMARY KEY, idx INTEGER NOT NULL, created_at REAL NOT NULL,
  consent_at REAL, consent_version TEXT, survey_json TEXT,
  finished_at REAL, withdrawn_at REAL);
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY, participant TEXT NOT NULL, config_hash TEXT NOT NULL,
  domain TEXT NOT NULL, task_id TEXT NOT NULL, position INTEGER NOT NULL,
  is_practice INTEGER NOT NULL, typing_condition TEXT NOT NULL,
  started_at REAL, ended_at REAL, end_reason TEXT, n_user_turns INTEGER DEFAULT 0,
  reward REAL, agent_cost REAL, run_path TEXT, error TEXT,
  FOREIGN KEY (participant) REFERENCES participants(code));
CREATE TABLE IF NOT EXISTS turns (
  session_id TEXT NOT NULL, turn INTEGER NOT NULL, sent_at REAL NOT NULL,
  n_chars INTEGER, diacritic_ratio REAL, compose_ms INTEGER, n_deletes INTEGER,
  n_paste_blocked INTEGER, agent_latency_ms INTEGER,
  PRIMARY KEY (session_id, turn));
CREATE TABLE IF NOT EXISTS post_task (
  session_id TEXT PRIMARY KEY, answers_json TEXT NOT NULL, created_at REAL NOT NULL);
"""


class DB:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    def exec(self, sql, args=()):
        with self._lock:
            cur = self._conn.execute(sql, args)
            self._conn.commit()
            return cur

    def one(self, sql, args=()):
        with self._lock:
            r = self._conn.execute(sql, args).fetchone()
            return dict(r) if r else None

    def all(self, sql, args=()):
        with self._lock:
            return [dict(r) for r in self._conn.execute(sql, args).fetchall()]

    # tiện ích
    def save_config(self, h, cfg):
        self.exec("INSERT OR IGNORE INTO run_config VALUES (?,?,?)",
                  (h, json.dumps(cfg, ensure_ascii=False, sort_keys=True), time.time()))
