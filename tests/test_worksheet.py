import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database as db
import worksheet


class WorksheetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'test.db'
        self.db_patch = patch.object(db, 'DB', self.path)
        self.db_patch.start()
        db.register('alice', 'alice-password')
        db.register('bob', 'bob-password')
        self.alice = db.authenticate('alice', 'alice-password')
        self.bob = db.authenticate('bob', 'bob-password')
        self.device = db.add_device(self.alice, 'LED')
        self.rows = [dict(component='C1', specification='100 µF', reading='98 µF', condition='Working', notes='Mark nearby; cause unknown.')]

    def tearDown(self):
        self.db_patch.stop()
        self.temp.cleanup()

    def test_offline_save_retry_and_edits(self):
        with patch.dict(os.environ, {'GENIFFY_API_KEY': 'test-placeholder'}), patch('memory.remember', side_effect=RuntimeError('offline')):
            self.assertEqual(worksheet.save(self.alice, self.device, self.rows, 'Note')[0], 'warning')
        saved = db.worksheet(self.alice, self.device)
        self.assertEqual(saved['rows'], self.rows)
        self.assertEqual(saved['synced_revision'], 0)
        with patch.dict(os.environ, {'GENIFFY_API_KEY': 'test-placeholder'}), patch('memory.remember') as remember:
            worksheet.save(self.alice, self.device, self.rows, 'Note')
            worksheet.save(self.alice, self.device, self.rows, 'Note')
            remember.assert_called_once()
            self.assertEqual(remember.call_args.kwargs['external_id'], f'worksheet_{self.device}')
        saved = db.worksheet(self.alice, self.device)
        self.assertEqual(saved['synced_revision'], 1)
        with patch.dict(os.environ, {'GENIFFY_API_KEY': ''}):
            worksheet.save(self.alice, self.device, [], '')
        saved = db.worksheet(self.alice, self.device)
        self.assertEqual(saved['rows'], [])
        self.assertEqual(saved['revision'], 2)
        self.assertEqual(saved['synced_revision'], 1)

    def test_ownership_and_pinning(self):
        db.save_worksheet(self.alice, self.device, self.rows, '')
        for operation in (lambda: db.worksheet(self.bob, self.device),
                          lambda: db.save_worksheet(self.bob, self.device, [], ''),
                          lambda: db.clear_worksheet(self.bob, self.device)):
            with self.assertRaises(PermissionError):
                operation()
        db.set_pinned(self.bob, self.device, True)
        self.assertFalse(db.devices(self.alice)[0][3])
        other = db.add_device(self.alice, 'AAAA')
        db.set_pinned(self.alice, self.device, True)
        self.assertEqual(db.devices(self.alice)[0][0], self.device)
        self.assertFalse(db.devices(self.alice)[1][3])
        db.clear_worksheet(self.alice, self.device)
        self.assertEqual(db.worksheet(self.alice, self.device)['rows'], [])

    def test_validate_blank_and_incomplete_rows(self):
        self.assertEqual(worksheet.normalize(worksheet.blank_rows()), [])
        with self.assertRaises(ValueError):
            worksheet.normalize([{'reading': '5 V'}])

    def test_existing_database_migration_preserves_devices(self):
        old_path = Path(self.temp.name) / 'old.db'
        with sqlite3.connect(old_path) as old:
            old.execute('CREATE TABLE users(id TEXT PRIMARY KEY, name TEXT UNIQUE, salt BLOB, password BLOB)')
            old.execute("CREATE TABLE devices(id TEXT PRIMARY KEY, user_id TEXT, name TEXT, status TEXT DEFAULT 'Unresolved')")
            old.execute('INSERT INTO users VALUES (?,?,?,?)', ('user', 'existing', b'salt', b'hash'))
            old.execute('INSERT INTO devices VALUES (?,?,?,?)', ('device', 'user', 'Existing device', 'Resolved'))
        with patch.object(db, 'DB', old_path):
            self.assertEqual(db.devices('user'), [('device', 'Existing device', 'Resolved', 0)])
            db.set_pinned('user', 'device', True)
            self.assertEqual(db.devices('user')[0][3], 1)
