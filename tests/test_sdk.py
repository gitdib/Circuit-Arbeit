"""Verify the installed SDK's wire calls with a fake HTTP service, no real key."""
import json
import unittest
from unittest.mock import patch
import httpx
from geniffy import Geniffy
import memory


class SDKTests(unittest.TestCase):
    def test_save_wait_recall_inspect_and_cleanup(self):
        user = 'b86d0c20-c8c2-4165-924e-0eb1f24e4d00'
        device = '66b4de01-15a0-4bfb-aa25-323f6c91b6cf'
        space = memory.space_name(user, device)
        calls = []

        def serve(request):
            calls.append((request.method, request.url.path))
            if request.method != 'DELETE':
                self.assertEqual(request.headers['X-Geniffy-Space'], space)
            if request.url.path == '/v1/memories':
                self.assertIn(device, json.loads(request.content)['text'])
                self.assertEqual(json.loads(request.content)['external_id'], f'worksheet_{device}')
                return httpx.Response(200, json={'source': {'id': 'test-source', 'status': 'reading'}})
            if request.url.path == '/v1/sources/test-source':
                return httpx.Response(200, json={'source': {'id': 'test-source', 'status': 'learned'}})
            if request.url.path == '/v1/briefing':
                return httpx.Response(200, json={'briefing': '5.02 volts measured.'})
            return httpx.Response(200, json={})

        with httpx.Client(transport=httpx.MockTransport(serve)) as http:
            sdk = Geniffy(api_key='test-placeholder-not-a-secret', http_client=http)
            with patch.object(memory, 'client', return_value=sdk):
                self.assertEqual(memory.remember(user, device, '5.02 V', external_id=f'worksheet_{device}').status, 'learned')
                self.assertIn('5.02', memory.recall(user, device))
                self.assertEqual(memory.inspect(user, device), {})
                memory.forget(user, device)
        self.assertEqual(calls, [('POST', '/v1/memories'), ('GET', '/v1/sources/test-source'), ('POST', '/v1/briefing'), ('GET', '/v1/export'), ('DELETE', f'/v1/spaces/{space}')])
