"""Host-only M20/M21 diary and idempotent M22 deltas; never calls an LLM."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path

from analyze_openhands_export import analyze
from attempt_metrics import summarize_attempts

FIELDS = ['timestamp', 'varianta', 'milnik', 'typ_udalosti', 'pocita_se_m20', 'pocita_se_m21', 'popis_udalosti', 'pouzity_prompt_nebo_akce', 'cas_behu_min', 'volani_llm', 'tokeny_in', 'tokeny_out', 'git_commit_hash']
EVENTS = {'MILESTONE_START': (0, 0), 'MILESTONE_APPROVED': (0, 0), 'MILESTONE_REJECTED': (1, 1), 'INTERVENTION_NUDGE': (1, 0), 'MANUAL_FIX': (1, 0), 'TASK_SPLIT': (1, 0), 'RATE_LIMIT_PAUSE': (0, 0)}


def evaluation_directory(path):
    directory = Path(path).resolve()
    repo = Path(__file__).resolve().parents[1]
    if directory == repo or repo in directory.parents or Path('/.dockerenv').exists():
        raise ValueError('The diary must be on the evaluator host, outside the agent repository/container.')
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def history(directory):
    ledger = directory / 'checkpoints.jsonl'
    return [json.loads(line) for line in ledger.read_text(encoding='utf-8').splitlines()] if ledger.exists() else []


def publish_csv(directory, entries):
    destination=directory/'intervention-log.csv'
    if destination.exists():
        with destination.open(encoding='utf-8',newline='') as file:
            reader=csv.DictReader(file)
            if reader.fieldnames != FIELDS:
                raise ValueError('Existing diary has a different schema; refusing to overwrite it.')
            old=list(reader)
        expected=[{key:str(value) for key,value in entry['row'].items()} for entry in entries]
        if old != expected[:len(old)]:
            raise ValueError('Diary contains manual/out-of-ledger edits; preserve and reconcile them before regenerating CSV.')
    temporary = directory / 'intervention-log.csv.tmp'
    with temporary.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(entry['row'] for entry in entries)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, destination)


def initialize(directory):
    directory = evaluation_directory(directory)
    publish_csv(directory, history(directory))
    (directory / 'README.txt').write_text('Evaluator-only evidence. Do not mount into the agent container.\ncheckpoints.jsonl is the authoritative append-only ledger; intervention-log.csv is a reproducible view.\nNA means unavailable, never zero. Preparation trials do not belong in this experiment diary.\nCSV timestamps use this host local time (Europe/Prague on the verified machine); ISO timestamps with offsets are retained in the ledger.\n', encoding='utf-8')
    return directory


def record(directory, proof, event, description, action='', commit='', export=None, journal=None):
    directory = evaluation_directory(directory)
    if event not in EVENTS:
        raise ValueError('Unknown methodology event')
    cid = proof['conversation_id']
    phase = proof.get('milestone')
    if not proof.get('verified') or not (phase == 'PLAN' or str(phase).startswith('SLICE-')):
        raise ValueError('Use a verified experiment session proof, never a setup trial.')
    lock = directory / '.checkpoint.lock'
    with lock.open('x'):
        pass
    try:
        entries = history(directory)
        previous = next((entry for entry in reversed(entries) if entry['conversation_id'] == cid), None)
        fingerprint = hashlib.sha256((cid + event + description + action + commit + (hashlib.sha256(Path(export).read_bytes()).hexdigest() if export else '')).encode()).hexdigest()
        if any(entry['checkpoint_id'] == fingerprint for entry in entries):
            publish_csv(directory, entries)
            return {'duplicate_ignored': True, 'checkpoint_id': fingerprint}
        if event == 'MILESTONE_START':
            if previous:
                raise ValueError('This conversation already has a start/checkpoint.')
            metrics = {'all_attempt_ids': [], 'model_api_attempts': 0, 'tokens_in': 0, 'tokens_out': 0}
            active, delta = 0.0, 0.0
        else:
            if not previous or not export or not journal:
                raise ValueError('A start row, exported trajectory and complete attempt journal are required.')
            report = analyze(Path(export), phase)
            if report['conversation_id'] != cid or report['open_running_interval'] or report['execution_status'] in ('running', 'waiting_for_confirmation'):
                raise ValueError('Checkpoint must match this stopped conversation.')
            if not report['single_agent_configuration_verified'] or report['llm_settings']['base_url'] != 'http://127.0.0.1:8108/v1alpha':
                raise ValueError('Unverified single-agent/gateway coverage.')
            metrics = summarize_attempts(Path(journal), cid, previous['all_attempt_ids'])
            if metrics['pending_attempt_ids']:
                raise ValueError('Requests still in flight; export again after they settle.')
            active = report['running_intervals_total_seconds']
            if active is None or active < previous['running_seconds']:
                raise ValueError('Active time is missing or checkpoint predates the ledger.')
            delta = active - previous['running_seconds']
        now = dt.datetime.now().astimezone()
        m20, m21 = EVENTS[event]
        row = dict(zip(FIELDS, [now.strftime('%Y-%m-%d %H:%M'), 'C-OpenHands', phase, event, m20, m21, description, action, round(delta/60, 6), metrics['model_api_attempts'], metrics['tokens_in'] if metrics['tokens_in'] is not None else 'NA', metrics['tokens_out'] if metrics['tokens_out'] is not None else 'NA', commit]))
        entry = {'checkpoint_id': fingerprint, 'timestamp_iso': now.isoformat(), 'conversation_id': cid, 'row': row, 'all_attempt_ids': metrics['all_attempt_ids'], 'running_seconds': active, 'delta_metrics': metrics}
        # Commit ledger first. A crash before publishing CSV is repaired by the
        # next invocation; replay cannot count the same checkpoint twice.
        with (directory/'checkpoints.jsonl').open('a', encoding='utf-8') as file:
            file.write(json.dumps(entry, ensure_ascii=False)+'\n')
            file.flush()
            os.fsync(file.fileno())
        entries.append(entry)
        publish_csv(directory, entries)
        return entry
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--log-dir', type=Path, required=True)
    parser.add_argument('--initialize', action='store_true')
    parser.add_argument('--proof', type=Path)
    parser.add_argument('--event', choices=sorted(EVENTS))
    parser.add_argument('--description', default='')
    parser.add_argument('--action', default='')
    parser.add_argument('--git-commit', default='')
    parser.add_argument('--export', type=Path)
    parser.add_argument('--journal', type=Path)
    args = parser.parse_args()
    if args.initialize:
        print('Initialized evaluator diary:', initialize(args.log_dir))
        return
    if not args.proof or not args.event:
        parser.error('--proof and --event are required unless --initialize is used')
    print(json.dumps(record(args.log_dir, json.loads(args.proof.read_text(encoding='utf-8')), args.event, args.description, args.action, args.git_commit, args.export, args.journal), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
