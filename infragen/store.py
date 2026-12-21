"""SQLite project persistence."""
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "infragen.sqlite3"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
          requirements TEXT NOT NULL DEFAULT '', provider TEXT NOT NULL DEFAULT 'AWS',
          status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
          architecture_json TEXT, files_json TEXT, validation_json TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_projects_updated ON projects(updated_at DESC);
        CREATE TABLE IF NOT EXISTS project_events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
          event_type TEXT NOT NULL, details_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS artifact_revisions (
          id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
          revision INTEGER NOT NULL, files_json TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT NOT NULL,
          UNIQUE(project_id, revision)
        );
        """)


def now():
    return datetime.now(timezone.utc).isoformat()


def decode(row):
    if row is None:
        return None
    item = dict(row)
    for field in ("architecture_json", "files_json", "validation_json"):
        item[field.removesuffix("_json")] = json.loads(item.pop(field)) if item.get(field) else None
    return item


def record_event(db, project_id, event_type, details=None):
    db.execute("INSERT INTO project_events(project_id,event_type,details_json,created_at) VALUES(?,?,?,?)", (project_id, event_type, json.dumps(details or {}), now()))
