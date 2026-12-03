"""Loopback-only native Gemini gate: pacing, daily circuit breaker, safe journal.

No model, prompt, credential or billing transformations. SDK owns retries.
Only the approved model's non-streaming generation endpoint is permitted.
"""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from zoneinfo import ZoneInfo

MODEL = 'gemini-3.5-flash-lite'
BASE_URL = 'http://127.0.0.1:8108/v1alpha'
INTERVAL = 5.1  # 12 RPM, within methodology's ~5-12 RPM and account's 15 RPM.
DAILY_LIMIT = 500
TOKEN_LIMIT = 250000
TOKEN_WINDOW_SECONDS = 65.0  # Reserve the entire TPM allowance per request; no guessed tokenizer.

PROTOCOL = 'gemini-request-gate-v1'
SOURCE_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
ALLOWED_PATH = re.compile(r'/v1(?:alpha|beta)/models/gemini-3\.5-flash-lite:generateContent\Z')


def pacific_day(now):
    return dt.datetime.fromtimestamp(now, dt.timezone.utc).astimezone(ZoneInfo('America/Los_Angeles')).date().isoformat()


class DailyLimit(Exception):
    pass


class Gate:
    def __init__(self, directory, clock=time.time, sleep=time.sleep, day=pacific_day):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / 'state.json'
        self.journal = self.directory / 'attempts.jsonl'
        self.clock, self.sleep, self.day = clock, sleep, day
        self.lock = threading.Lock()
        # A corrupt state fails closed rather than silently resetting the budget.
        self.state = json.loads(self.path.read_text()) if self.path.exists() else {'last_start': None, 'day': None, 'attempts': 0, 'blocked_day': None}
        if not isinstance(self.state.get('attempts'), int) or self.state['attempts'] < 0:
            raise ValueError('Invalid gate state')

    def save(self):
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.state), encoding='utf-8')
        os.chmod(temporary, 0o600)
        os.replace(temporary, self.path)

    def log(self, kind, **fields):
        with self.journal.open('a', encoding='utf-8') as file:
            file.write(json.dumps({'timestamp': dt.datetime.now(dt.timezone.utc).isoformat(), 'kind': kind, **fields}) + '\n')
            file.flush()
            os.fsync(file.fileno())
        os.chmod(self.journal, 0o600)

    def reserve(self, request_id, conversation_id=None):
        with self.lock:
            now = self.clock()
            wait = max(0, (self.state['last_start'] or 0) + INTERVAL - now, self.state.get('token_window_until', 0) - now)
            if wait:
                self.log('throttle_wait', request_id=request_id, seconds=round(wait, 6), conversation_id=conversation_id, reason='rpm_or_full_tpm_reservation', reserved_input_tokens=TOKEN_LIMIT)
                self.sleep(wait)
            now = self.clock()
            day = self.day(now)
            if self.state['day'] != day:
                self.state.update(day=day, attempts=0, blocked_day=None)
            if self.state['blocked_day'] == day or self.state['attempts'] >= DAILY_LIMIT:
                self.log('RATE_LIMIT_PAUSE', request_id=request_id, reason='daily_quota_exhausted', conversation_id=conversation_id)
                raise DailyLimit
            self.state['last_start'] = now
            self.state['token_window_until'] = now + TOKEN_WINDOW_SECONDS
            self.state['attempts'] += 1
            self.save()
            # Persist BEFORE sending: interrupted/in-flight attempts remain counted.
            self.log('request_start', request_id=request_id, model=MODEL, conversation_id=conversation_id, day=day, daily_attempt=self.state['attempts'], start_epoch=now)

    def block_daily(self, request_id):
        with self.lock:
            self.state['blocked_day'] = self.day(self.clock())
            self.save()
            self.log('RATE_LIMIT_PAUSE', request_id=request_id, reason='provider_daily_quota_exhausted')


def daily_quota(body):
    text = body.decode('utf-8', errors='replace').lower()
    return any(marker in text for marker in ('perday', 'per_day', 'per day', 'daily quota', 'daily limit', 'quota_exhausted'))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass  # Default HTTP logs may leak query parameters or credentials.

    def reply(self, status, body, retry_after=None):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        if retry_after:
            self.send_header('Retry-After', retry_after)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.path != '/health':
            self.reply(404, b'{}')
            return
        self.reply(200, json.dumps({'protocol': PROTOCOL, 'source_sha256': SOURCE_SHA, 'interval_seconds': INTERVAL, 'rpm': 12, 'account_rpm_limit': 15, 'input_tpm_limit': TOKEN_LIMIT, 'token_reservation_per_request': TOKEN_LIMIT, 'token_window_seconds': TOKEN_WINDOW_SECONDS, 'daily_limit': DAILY_LIMIT, 'model': MODEL}).encode())

    def do_POST(self):
        if not ALLOWED_PATH.fullmatch(self.path):
            self.reply(400, b'{"error":{"code":400,"message":"Only the approved non-streaming Gemini generation endpoint is allowed."}}')
            return
        length = int(self.headers.get('Content-Length', '0'))
        if length <= 0 or length > 16 * 1024 * 1024:
            self.reply(413, b'{}')
            return
        key = self.headers.get('x-goog-api-key')
        if not key:
            self.reply(401, b'{"error":{"code":401,"message":"Missing Gemini API key header."}}')
            return
        body = self.rfile.read(length)
        identity = str(uuid.uuid4())
        conversation = self.headers.get('X-Experiment-Session')
        if conversation and not re.fullmatch(r'[0-9a-f-]{36}', conversation):
            conversation = None
        gate = self.server.gate
        try:
            gate.reserve(identity, conversation)
        except DailyLimit:
            self.reply(429, b'{"error":{"code":429,"status":"RESOURCE_EXHAUSTED","message":"insufficient_quota: daily limit exhausted; pause until the next Pacific quota day."}}')
            return
        started = time.monotonic()
        request = urllib.request.Request('https://generativelanguage.googleapis.com' + self.path, data=body, headers={'Content-Type': 'application/json', 'x-goog-api-key': key}, method='POST')
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        try:
            with opener.open(request, timeout=45) as response:
                status, result, retry_after = response.status, response.read(), response.headers.get('Retry-After')
        except urllib.error.HTTPError as error:
            status, result, retry_after = error.code, error.read(), error.headers.get('Retry-After')
            error.close()
        except (urllib.error.URLError, TimeoutError, OSError):
            status, result, retry_after = 503, b'{"error":{"code":503,"message":"Gateway upstream transport error; outcome may be unknown."}}', None
        provider_status = status
        usage = None
        if status == 200:
            try:
                raw = json.loads(result).get('usageMetadata', {})
                usage = {k: raw.get(k) for k in ['promptTokenCount', 'candidatesTokenCount', 'thoughtsTokenCount', 'cachedContentTokenCount', 'totalTokenCount']}
            except (ValueError, AttributeError):
                pass
        if status == 429 and daily_quota(result):
            gate.block_daily(identity)
            # SDK 1.63.1 recognizes this marker, but not Google's PerDay quota ID.
            # Preserve the provider details while preventing pointless SDK retries.
            try:
                parsed = json.loads(result)
                parsed['error']['message'] = 'insufficient_quota: ' + parsed['error'].get('message', 'provider daily quota exhausted')
                result = json.dumps(parsed).encode()
            except (ValueError, KeyError, TypeError):
                result = b'{"error":{"code":429,"status":"RESOURCE_EXHAUSTED","message":"insufficient_quota: provider daily quota exhausted."}}'
        if status == 429 and not daily_quota(result):
            # Gemini/LiteLLM misclassifies some quota messages as BadRequest.
            # Preserve the payload, but expose a retryable transport status.
            try:
                parsed = json.loads(result)
                parsed['error']['code'] = 503
                parsed['error']['status'] = 'UNAVAILABLE'
                parsed['error']['message'] = 'Temporary upstream HTTP 429; retry after token window. ' + parsed['error'].get('message', '')
                result = json.dumps(parsed).encode()
            except (ValueError, KeyError, TypeError):
                result = b'{"error":{"code":503,"message":"Temporary upstream HTTP 429"}}'
            status, retry_after = 503, '65'
        with gate.lock:
            gate.state['token_window_until'] = gate.clock() + TOKEN_WINDOW_SECONDS
            gate.save()
            gate.log('request_end', request_id=identity, conversation_id=conversation, http_status=provider_status, downstream_http_status=status, elapsed_seconds=round(time.monotonic()-started, 6), usage_metadata=usage)
        self.reply(status, result, retry_after)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 8108), Handler)
    server.gate = Gate(Path.home() / '.openhands' / 'request-gate')
    server.serve_forever()


if __name__ == '__main__':
    main()
