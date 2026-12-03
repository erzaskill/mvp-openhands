"""Count actual gateway attempts and native Gemini usage without snapshot sums."""
import json


def load_attempts(path, conversation_id):
    starts, ends = {}, {}
    for line in path.read_text(encoding='utf-8').splitlines():
        event = json.loads(line)
        if event.get('conversation_id') != conversation_id:
            continue
        kind = event.get('kind')
        if kind not in ('request_start', 'request_end'):
            continue
        target = starts if kind == 'request_start' else ends
        identity = event['request_id']
        if identity in target and target[identity] != event:
            raise ValueError('Conflicting journal records for request ' + identity)
        target[identity] = event
    if set(ends) - set(starts):
        raise ValueError('Journal lacks request starts; use a complete checkpoint export.')
    return starts, ends


def summarize_attempts(path, conversation_id, previous_ids=()):
    starts, ends = load_attempts(path, conversation_id)
    previous = set(previous_ids)
    if previous - set(starts):
        raise ValueError('Journal checkpoint is older or incomplete compared with the ledger.')
    selected = sorted(set(starts) - previous)
    inputs, candidates, thoughts = [], [], []
    missing, in_flight = [], []
    for identity in selected:
        end = ends.get(identity)
        if end is None:
            in_flight.append(identity)
        usage = (end or {}).get('usage_metadata') or {}
        values = [usage.get(k) for k in ['promptTokenCount', 'candidatesTokenCount', 'thoughtsTokenCount']]
        if not end or end.get('http_status') != 200 or any(not isinstance(value, int) or value < 0 for value in values):
            missing.append(identity)
            continue
        inputs.append(values[0])
        candidates.append(values[1])
        thoughts.append(values[2])
    # Native prompt count already includes cached tokens. Native candidates count
    # excludes thoughts; their sum matches this SDK's completion_tokens field.
    complete = not missing
    return {
        'attempt_ids': selected, 'all_attempt_ids': sorted(starts),
        'model_api_attempts': len(selected), 'pending_attempt_ids': in_flight,
        'unknown_usage_attempt_ids': missing,
        'tokens_in': sum(inputs) if complete else None,
        'tokens_out': sum(candidates) + sum(thoughts) if complete else None,
        'candidate_tokens_known': sum(candidates), 'reasoning_tokens_known': sum(thoughts),
        'known_input_tokens_lower_bound': sum(inputs),
        'known_output_tokens_lower_bound': sum(candidates) + sum(thoughts),
        'usage_complete': complete,
        'counting_scope': 'Native generation attempts routed through the gateway for this conversation; no retries counted from exception/event counts.',
    }
