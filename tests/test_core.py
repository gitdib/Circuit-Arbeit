import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import database
import memory


class CoreTests(unittest.TestCase):
    def test_account_and_device_isolation(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(database, 'DB', Path(directory) / 'test.db'):
            database.register('alice', 'long-password')
            database.register('bob', 'another-password')
            a = database.authenticate('alice', 'long-password')
            b = database.authenticate('bob', 'another-password')
            self.assertIsNone(database.authenticate('alice', 'wrong'))
            database.add_device(a, 'LED')
            self.assertEqual(len(database.devices(a)), 1)
            self.assertEqual(database.devices(b), [])
            d = database.devices(a)[0][0]
            self.assertNotEqual(memory.space_name(a, d), memory.space_name(b, d))
            database.set_status(b, d, 'Resolved')
            self.assertEqual(database.devices(a)[0][2], 'Unresolved')

    def test_memory_calls_are_bound_and_waited(self):
        from unittest.mock import MagicMock
        user = 'b86d0c20-c8c2-4165-924e-0eb1f24e4d00'
        device = '66b4de01-15a0-4bfb-aa25-323f6c91b6cf'
        client = MagicMock()
        mem = client.space.return_value
        mem.memories.add.return_value.id = 'source-1'
        mem.sources.wait.return_value.status = 'learned'
        with patch.object(memory, 'client', return_value=client):
            memory.remember(user, device, '5.02 V')
            memory.recall(user, device)
            memory.forget(user, device)
        client.space.assert_called_with(memory.space_name(user, device))
        mem.sources.wait.assert_called_once_with('source-1')
        self.assertIn(device, mem.briefing.call_args.kwargs['cue'])
        client.forget_space.assert_called_once_with(memory.space_name(user, device))

    def test_incomplete_learning_is_not_reported_as_success(self):
        from unittest.mock import MagicMock
        user = 'b86d0c20-c8c2-4165-924e-0eb1f24e4d00'
        device = '66b4de01-15a0-4bfb-aa25-323f6c91b6cf'
        client = MagicMock()
        source = client.space.return_value.sources.wait.return_value
        source.id = 'source-1'
        with patch.object(memory, 'client', return_value=client):
            for status in ('reading', 'waiting', 'failed'):
                source.status = status
                with self.subTest(status=status), self.assertRaises(memory.LearningIncomplete):
                    memory.remember(user, device, '5.02 V')


if __name__ == '__main__':
    unittest.main()
