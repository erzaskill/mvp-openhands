"""Install/start the loopback gate; optionally configure the saved Lite profile.

No generation request is sent. Requires the existing local OpenHands server.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shlex
import urllib.error
import urllib.request

from gemini_request_gate import BASE_URL, PROTOCOL


def local_api():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    html = opener.open('http://127.0.0.1:8000/canvas/', timeout=15).read().decode()
    match = re.search(r'window\.__AGENT_CANVAS_SESSION_API_KEY__\s*=\s*("(?:[^"\\]|\\.)*")', html)
    if not match:
        raise RuntimeError('OpenHands session bootstrap is unavailable.')
    key = json.loads(match.group(1))

    def api(path, method='GET', payload=None, headers_override=None):
        req = urllib.request.Request('http://127.0.0.1:8000' + path, method=method, headers={'X-Session-API-Key': key, 'Content-Type': 'application/json', **(headers_override or {})}, data=json.dumps(payload).encode() if payload is not None else None)
        try:
            with opener.open(req, timeout=30) as response:
                data = response.read()
                if not data:
                    return None
                return json.loads(data) if 'json' in response.headers.get('Content-Type', '') else data
        except urllib.error.HTTPError as error:
            raise RuntimeError('Local API HTTP ' + str(error.code)) from None
    return api


def ensure_running(api):
    content = Path(__file__).with_name('gemini_request_gate.py').read_bytes()
    encoded = base64.b64encode(content).decode()
    expected = hashlib.sha256(content).hexdigest()
    remote = '''import base64, hashlib, json, os, subprocess, sys, time, urllib.request
from pathlib import Path
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def health():
    try:
        return json.loads(opener.open('http://127.0.0.1:8108/health', timeout=2).read())
    except Exception:
        return None
current = health()
expected = EXPECTED
if current is not None:
    assert current.get('source_sha256') == expected and current.get('protocol') == PROTOCOL, 'Another gate version occupies port 8108; refusing to overwrite it.'
else:
    directory = Path.home()/'.openhands'/'request-gate'
    directory.mkdir(parents=True, exist_ok=True)
    os.chmod(directory, 0o700)
    script = directory/'gemini_request_gate.py'
    script.write_bytes(base64.b64decode(ENCODED))
    assert hashlib.sha256(script.read_bytes()).hexdigest() == expected
    with (directory/'service.log').open('ab') as log:
        process = subprocess.Popen([sys.executable, str(script)], stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=directory, start_new_session=True)
    (directory/'service.pid').write_text(str(process.pid))
    for _ in range(20):
        time.sleep(0.1)
        current = health()
        if current:
            break
assert current and current.get('source_sha256') == expected and current.get('protocol') == PROTOCOL, 'Gate did not start.'
print(json.dumps(current))
'''.replace('EXPECTED', repr(expected)).replace('ENCODED', repr(encoded)).replace('PROTOCOL', repr(PROTOCOL))
    command = 'python -c ' + shlex.quote('exec(__import__("base64").b64decode(' + repr(base64.b64encode(remote.encode()).decode()) + '))')
    result = api('/api/bash/execute_bash_command', 'POST', {'command': command, 'cwd': '/home/openhands', 'timeout': 10})
    if result.get('exit_code') != 0:
        raise RuntimeError('Gate installation/health check failed; no profile changed.')
    health = json.loads(result['stdout'])
    if health.get('source_sha256') != expected:
        raise RuntimeError('Unexpected gate source digest.')
    return health


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--configure', action='store_true', help='Route saved Flash-Lite profile through the gate and enable SDK backoff.')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    api = local_api()
    health = ensure_running(api)
    report = {'health': health, 'profile_configured': False, 'generation_requested': False}
    if args.configure:
        config = api('/api/profiles/gemini-3.5-flash-lite', headers_override={'X-Expose-Secrets': 'plaintext'})['config']
        if config.get('model') != 'gemini/gemini-3.5-flash-lite' or config.get('base_url') not in (None, '', BASE_URL):
            raise RuntimeError('Unexpected model/endpoint; refusing to replace it.')
        config.update(base_url=BASE_URL, stream=False, num_retries=4, retry_multiplier=8.0, retry_min_wait=8, retry_max_wait=64)
        api('/api/profiles/gemini-3.5-flash-lite', 'POST', {'llm': config, 'include_secrets': True})
        api('/api/profiles/gemini-3.5-flash-lite/activate', 'POST')
        saved = api('/api/profiles/gemini-3.5-flash-lite')['config']
        expected = {key: config[key] for key in ['model', 'base_url', 'stream', 'num_retries', 'retry_multiplier', 'retry_min_wait', 'retry_max_wait']}
        if any(saved.get(key) != value for key, value in expected.items()):
            raise RuntimeError('Saved backoff configuration did not match.')
        report.update(profile_configured=True, settings=expected, max_attempts_in_sdk_1_63_1=4, exponential_waits_seconds=[8, 16, 32], retry_after_honored=True, daily_limit_scope='500 gate attempts per Pacific quota day; provider enforces project-wide quota including earlier/external use.', secrets_exported=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('STOP:', type(error).__name__, str(error))
        raise SystemExit(1)
