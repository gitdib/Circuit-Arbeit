"""Local accounts, device metadata and editable worksheets; Geniffy provides recall."""
import hashlib
import hmac
import json
import os
import sqlite3
import uuid
from pathlib import Path
from contextlib import contextmanager

DB = Path(os.getenv("CIRCUITRECALL_DB", "circuitrecall.db"))


@contextmanager
def connect():
    db = sqlite3.connect(DB)
    try:
        with db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL, salt BLOB NOT NULL, password BLOB NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS devices (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), name TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Unresolved')")
            if 'pinned' not in {row[1] for row in db.execute('PRAGMA table_info(devices)')}:
                db.execute('ALTER TABLE devices ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0')
            db.execute("""CREATE TABLE IF NOT EXISTS worksheets (
                device_id TEXT PRIMARY KEY REFERENCES devices(id),
                rows_json TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '',
                revision INTEGER NOT NULL DEFAULT 1,
                synced_revision INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            yield db
    finally:
        db.close()


def derive(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 600_000)


def register(name, password):
    if not name.strip() or len(password) < 10:
        raise ValueError('Enter a username and a password of at least 10 characters.')
    salt = os.urandom(16)
    with connect() as db:
        db.execute('INSERT INTO users VALUES (?, ?, ?, ?)', (str(uuid.uuid4()), name.strip(), salt, derive(password, salt)))


def authenticate(name, password):
    with connect() as db:
        row = db.execute('SELECT id, salt, password FROM users WHERE name=?', (name.strip(),)).fetchone()
    if row and hmac.compare_digest(derive(password, row[1]), row[2]):
        return row[0]
    return None


def devices(user_id):
    with connect() as db:
        return db.execute('SELECT id, name, status, pinned FROM devices WHERE user_id=? ORDER BY pinned DESC, name COLLATE NOCASE, id', (user_id,)).fetchall()


def add_device(user_id, name):
    if not name.strip():
        raise ValueError('Enter a device name.')
    device_id = str(uuid.uuid4())
    with connect() as db:
        db.execute('INSERT INTO devices(id,user_id,name) VALUES (?,?,?)', (device_id, user_id, name.strip()))
    return device_id


def set_status(user_id, device_id, status):
    if status not in ('Resolved', 'Unresolved'):
        raise ValueError('Invalid repair status.')
    with connect() as db:
        db.execute('UPDATE devices SET status=? WHERE id=? AND user_id=?', (status, device_id, user_id))


def set_pinned(user_id, device_id, pinned):
    with connect() as db:
        db.execute('UPDATE devices SET pinned=? WHERE id=? AND user_id=?', (int(bool(pinned)), device_id, user_id))


def _require_owner(db, user_id, device_id):
    if not db.execute('SELECT 1 FROM devices WHERE id=? AND user_id=?', (device_id, user_id)).fetchone():
        raise PermissionError('Device is not in this account.')


def worksheet(user_id, device_id):
    with connect() as db:
        _require_owner(db, user_id, device_id)
        row = db.execute('SELECT rows_json, notes, revision, synced_revision, updated_at FROM worksheets WHERE device_id=?', (device_id,)).fetchone()
    if row is None:
        return {'rows': [], 'notes': '', 'revision': 0, 'synced_revision': 0, 'updated_at': None}
    return dict(zip(('rows', 'notes', 'revision', 'synced_revision', 'updated_at'), (json.loads(row[0]), *row[1:])))


def save_worksheet(user_id, device_id, rows, notes):
    data = json.dumps(rows, ensure_ascii=False, sort_keys=True)
    with connect() as db:
        _require_owner(db, user_id, device_id)
        old = db.execute('SELECT rows_json, notes, revision FROM worksheets WHERE device_id=?', (device_id,)).fetchone()
        if old and old[:2] == (data, notes):
            return old[2]
        revision = old[2] + 1 if old else 1
        db.execute('''INSERT INTO worksheets (device_id, rows_json, notes, revision) VALUES (?,?,?,?)
            ON CONFLICT(device_id) DO UPDATE SET rows_json=excluded.rows_json, notes=excluded.notes,
            revision=excluded.revision, updated_at=CURRENT_TIMESTAMP''', (device_id, data, notes, revision))
    return revision


def mark_synced(user_id, device_id, revision):
    with connect() as db:
        _require_owner(db, user_id, device_id)
        db.execute('UPDATE worksheets SET synced_revision=? WHERE device_id=? AND revision=?', (revision, device_id, revision))


def clear_worksheet(user_id, device_id):
    with connect() as db:
        _require_owner(db, user_id, device_id)
        db.execute('DELETE FROM worksheets WHERE device_id=?', (device_id,))
