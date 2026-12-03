"""Export redacted actual-attempt metadata to an evaluator-only host directory."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import shlex

from ensure_request_gate import local_api


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise RuntimeError('Output exists; choose a fresh checkpoint filename.')
    source = '''import base64, hashlib, json
from pathlib import Path
path=Path.home()/'.openhands'/'request-gate'/'attempts.jsonl'
data=path.read_bytes()
print(json.dumps({'base64':base64.b64encode(data).decode(), 'sha256':hashlib.sha256(data).hexdigest(), 'bytes':len(data)}))
'''
    command = 'python -c ' + shlex.quote(source)
    result = local_api()('/api/bash/execute_bash_command', 'POST', {'command': command, 'cwd': '/home/openhands', 'timeout': 10})
    if result.get('exit_code') != 0:
        raise RuntimeError('Cannot read the journal.')
    record = json.loads(result['stdout'])
    data = base64.b64decode(record['base64'], validate=True)
    if len(data) != record['bytes'] or hashlib.sha256(data).hexdigest() != record['sha256']:
        raise RuntimeError('Journal transport integrity check failed.')
    events = [json.loads(line) for line in data.splitlines()]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as file:
        file.write(data)
    print('Exported', len(events), 'redacted journal records to', args.output)
    print('SHA256:', record['sha256'])


if __name__ == '__main__':
    main()
