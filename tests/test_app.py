"""Exercise device navigation and worksheets without external service calls."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
import database


def by_label(elements, label):
    return next(item for item in elements if item.label == label)


class AppTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.db_patch = patch.object(database, 'DB', Path(self.directory.name) / 'test.db')
        self.db_patch.start()
        self.environment = patch.dict(os.environ, {'GENIFFY_API_KEY': ''})
        self.environment.start()
        database.register('demo', 'long-demo-password')
        self.user = database.authenticate('demo', 'long-demo-password')
        self.app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run()
        by_label(self.app.text_input, 'Username').input('demo')
        by_label(self.app.text_input, 'Password').input('long-demo-password')
        by_label(self.app.button, 'Sign in').click().run()
        by_label(self.app.text_input, 'Device name').input('Fictional 5 V LED')
        by_label(self.app.button, 'Create device').click().run()
        self.device = database.devices(self.user)[0][0]

    def tearDown(self):
        self.environment.stop()
        self.db_patch.stop()
        self.directory.cleanup()

    def edit_component(self):
        generation = self.app.session_state['editor_generation']
        self.app.session_state[f'components_{self.device}_{generation}'] = {
            'edited_rows': {0: {'component': 'Capacitor', 'specification': '100 µF / 10 V',
                                'reading': '98 µF', 'condition': 'Working', 'notes': 'Brown mark nearby; cause unknown.'}},
            'added_rows': [], 'deleted_rows': []}
        self.app.run()

    def test_save_worksheet_and_recall_before_model(self):
        self.edit_component()
        by_label(self.app.text_area, 'Additional notes').input('LED replacement did not fix the fault.')
        with patch.dict(os.environ, {'GENIFFY_API_KEY': 'test-placeholder'}), patch('memory.remember') as remember:
            by_label(self.app.button, 'Save').click().run()
            remember.assert_called_once()
            self.assertEqual(remember.call_args.args[0], self.user)
            self.assertIn('98 µF', remember.call_args.args[2])
        saved = database.worksheet(self.user, self.device)
        self.assertEqual(saved['rows'][0]['component'], 'Capacitor')
        self.assertEqual(saved['synced_revision'], saved['revision'])
        events = []
        with patch('memory.recall', side_effect=lambda *args: events.append('recall') or 'LED already replaced.'), patch('diagnostics.advise', side_effect=lambda *args: events.append('model') or 'Inspect with power disconnected.') as advise:
            by_label(self.app.button, 'Suggest next step').click().run()
            self.assertEqual(events, ['recall', 'model'])
            self.assertEqual(advise.call_args.args[1], 'LED already replaced.')
        self.assertEqual(len(self.app.exception), 0)

    def test_memory_off_and_recall_failure(self):
        with patch('memory.recall', side_effect=RuntimeError('offline')), patch('diagnostics.advise') as advise:
            by_label(self.app.button, 'Suggest next step').click().run()
            advise.assert_not_called()
        self.app.toggle[0].set_value(False).run()
        with patch('memory.recall') as recall, patch('diagnostics.advise', return_value='No history.') as advise:
            by_label(self.app.button, 'Suggest next step').click().run()
            recall.assert_not_called()
            self.assertEqual(advise.call_args.args[1], '')
        self.assertEqual(len(self.app.exception), 0)

    def test_pin_switch_and_keep_draft(self):
        self.edit_component()
        by_label(self.app.text_area, 'Additional notes').input('Draft for the first device.').run()
        by_label(self.app.button, 'Pin device').click().run()
        self.assertTrue(database.devices(self.user)[0][3])
        by_label(self.app.text_input, 'Device name').input('Second device')
        by_label(self.app.button, 'Create device').click().run()
        self.assertEqual(self.app.title[0].value, 'Second device')
        self.assertEqual(self.app.text_area[0].value, '')
        by_label(self.app.button, 'Fictional 5 V LED').click().run()
        self.assertEqual(self.app.text_area[0].value, 'Draft for the first device.')
        self.assertEqual(self.app.session_state['drafts'][self.device]['rows'][0]['component'], 'Capacitor')
        by_label(self.app.button, 'Save').click().run()
        self.assertEqual(database.worksheet(self.user, self.device)['rows'][0]['component'], 'Capacitor')
        by_label(self.app.button, 'Sign out').click().run()
        by_label(self.app.text_input, 'Username').input('demo')
        by_label(self.app.text_input, 'Password').input('long-demo-password')
        by_label(self.app.button, 'Sign in').click().run()
        self.assertEqual(self.app.title[0].value, 'Fictional 5 V LED')
        self.assertEqual(self.app.session_state['drafts'][self.device]['rows'][0]['component'], 'Capacitor')
        self.assertEqual(len(self.app.exception), 0)
