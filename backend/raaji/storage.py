import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


@contextmanager
def connection():
    path = os.getenv('RAAJI_DB_PATH', str(Path(__file__).resolve().parents[1] / 'raaji.sqlite3'))
    db = sqlite3.connect(path, timeout=15)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS assessments (id TEXT PRIMARY KEY, updated TEXT, body TEXT)')
        with db:
            yield db
    finally:
        db.close()


def now():
    return datetime.now(timezone.utc).isoformat()


def create(state):
    state.update(id=str(uuid4()), updated=now(), version=0)
    with connection() as db:
        db.execute('INSERT INTO assessments VALUES (?, ?, ?)', (state['id'], state['updated'], json.dumps(state)))
    return state


def get(id):
    with connection() as db:
        row = db.execute('SELECT body FROM assessments WHERE id = ?', (str(id),)).fetchone()
    return json.loads(row[0]) if row else None


def save(state):
    version = state['version']
    state.update(updated=now(), version=version + 1)
    with connection() as db:
        cursor = db.execute(
            "UPDATE assessments SET updated = ?, body = ? WHERE id = ? AND json_extract(body, '$.version') = ?",
            (state['updated'], json.dumps(state), state['id'], version))
        return cursor.rowcount == 1


def all_assessments():
    with connection() as db:
        rows = db.execute('SELECT body FROM assessments ORDER BY updated DESC').fetchall()
    return [json.loads(row[0]) for row in rows]
