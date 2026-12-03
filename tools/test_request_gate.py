"""Offline safety/behavior tests; never contacts Google or reads a real API key."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import io

import gemini_request_gate as gate_module


class Clock:
    def __init__(self):
        self.now = 100.0
    def time(self):
        return self.now
    def sleep(self, seconds):
        self.now += seconds


class GateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.clock = Clock()
        self.day = '2026-12-01'
        self.gate = self.load()
    def tearDown(self):
        self.temporary.cleanup()
    def load(self):
        return gate_module.Gate(self.temporary.name, self.clock.time, self.clock.sleep, lambda _: self.day)
    def test_rolling_window_and_restart(self):
        starts = []
        for i in range(31):
            if i == 16:
                self.gate = self.load()
            self.gate.reserve(str(i))
            starts.append(self.clock.now)
        self.assertTrue(all(b-a >= 5.099999 for a,b in zip(starts, starts[1:])))
        self.assertTrue(all(sum(start <= t < start+60 for t in starts) <= 12 for start in starts))
        self.assertEqual(self.gate.state['attempts'], 31)
    def test_daily_budget_and_pacific_day_reset(self):
        self.gate.reserve('first')
        self.gate.state['attempts'] = 499
        self.gate.reserve('last')
        with self.assertRaises(gate_module.DailyLimit):
            self.load().reserve('blocked')
        self.day = '2026-12-02'
        next_day = self.load()
        next_day.reserve('new-day')
        self.assertEqual(next_day.state['attempts'], 1)
    def test_provider_daily_breaker_survives_restart(self):
        self.gate.reserve('a')
        self.gate.block_daily('a')
        with self.assertRaises(gate_module.DailyLimit):
            self.load().reserve('b')
    def test_corrupt_state_fails_closed(self):
        self.gate.path.write_text('{bad json')
        with self.assertRaises(ValueError):
            self.load()
    def test_full_token_budget_survives_restart(self):
        self.gate.reserve('a')
        first = self.clock.now
        self.load().reserve('b')
        self.assertGreaterEqual(self.clock.now-first, 65)
    def test_transient_token_429_is_retryable_and_journal_keeps_429(self):
        server = gate_module.ThreadingHTTPServer(('127.0.0.1', 0), gate_module.Handler)
        server.gate = self.gate
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        class FakeUpstream:
            def open(self, request, timeout):
                raise urllib.error.HTTPError(request.full_url, 429, 'quota', {}, io.BytesIO(b'{"error":{"code":429,"message":"GenerateContentInputTokensPerModelPerMinute-FreeTier"}}'))
        connection = http.client.HTTPConnection(*server.server_address, timeout=5)
        try:
            with patch.object(gate_module.urllib.request, 'build_opener', return_value=FakeUpstream()):
                connection.request('POST','/v1alpha/models/gemini-3.5-flash-lite:generateContent',b'{}',{'x-goog-api-key':'synthetic'})
                response=connection.getresponse()
                self.assertEqual(response.status,503)
                self.assertEqual(response.getheader('Retry-After'),'65')
                self.assertEqual(json.loads(response.read())['error']['code'],503)
            records=[json.loads(line) for line in self.gate.journal.read_text().splitlines()]
            end=next(x for x in records if x['kind']=='request_end')
            self.assertEqual(end['http_status'],429)
            self.assertEqual(end['downstream_http_status'],503)
            self.assertIsNone(self.gate.state['blocked_day'])
        finally:
            connection.close(); server.shutdown(); server.server_close(); thread.join()
    def test_http_forwarding_redaction_and_daily_429(self):
        server = gate_module.ThreadingHTTPServer(('127.0.0.1', 0), gate_module.Handler)
        server.gate = self.gate
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        captured = []
        class FakeUpstream:
            def open(self, request, timeout):
                captured.append(request)
                raise urllib.error.HTTPError(request.full_url, 429, 'quota', {'Retry-After':'60'}, io.BytesIO(b'{"error":{"code":429,"message":"Quota RequestsPerDay exceeded"}}'))
        connection = http.client.HTTPConnection(*server.server_address, timeout=5)
        try:
            with patch.object(gate_module.urllib.request, 'build_opener', return_value=FakeUpstream()):
                endpoint = '/v1alpha/models/gemini-3.5-flash-lite:generateContent'
                for i in range(2):
                    connection.request('POST', endpoint, b'{"contents":"private prompt marker"}', {'x-goog-api-key':'synthetic-secret-marker'})
                    response = connection.getresponse()
                    self.assertEqual(response.status, 429)
                    if i == 0:
                        self.assertEqual(response.getheader('Retry-After'), '60')
                    self.assertIn(b'insufficient_quota', response.read())
                self.assertEqual(len(captured), 1)
                self.assertEqual(captured[0].full_url, 'https://generativelanguage.googleapis.com'+endpoint)
                self.assertEqual(captured[0].get_header('X-goog-api-key'), 'synthetic-secret-marker')
                connection.request('POST', endpoint+'?key=never-forward-this', b'{}', {'x-goog-api-key':'synthetic'})
                response = connection.getresponse()
                self.assertEqual(response.status, 400)
                response.read()
            journal = self.gate.journal.read_text()
            self.assertNotIn('private prompt marker', journal)
            self.assertNotIn('synthetic-secret-marker', journal)
            self.assertIn('RATE_LIMIT_PAUSE', journal)
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main(verbosity=2)
