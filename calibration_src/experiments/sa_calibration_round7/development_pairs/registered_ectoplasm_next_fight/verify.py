"""Audit the raw original runs, every paired action, and the two full simulation replays."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_reward(root, *, enemy, before_steps, gold, health, next_steps, next_floor):
    inp = root / 'INPUT_5965.json'
    data = read(inp)
    result = read(root / 'NATURAL_5965.json')
    route_path = root / 'ROUTE_5965.json.gz'
    row = json.loads(gzip.decompress(route_path.read_bytes()))
    assert len(data['inputs']) == before_steps and row['actions'][:before_steps] == data['inputs']
    assert len(row['actions']) == result['steps'] == next_steps and row['engine_floor'] == next_floor
    assert result['route'] == sha(route_path) and row['determinism']['matched']
    assert row['trace_sha256'] == row['determinism']['repeat_trace_sha256']
    assert row['seed'] == data['job']['seed'] and row['strategy'] == data['job']['strategy']
    assert row['process_rng']['process_initial_words'] == data['job']['process_rng']['initial_words']
    assert result['incomplete'] == 0 and result['first_semantic'] is None
    comparisons = 0
    for branch in ('card', 'bowl'):
        original_path = root / f'ORIGINAL_5965_{branch}.json'
        original = read(original_path)
        paired = read(root / f'PAIRED_5965_{branch}.json')
        assert original['input'] == sha(inp)
        assert original['source'] == '880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
        assert original['status'] == 'settled' and original['event'] == [
            dict(page='NONE', enemies=[enemy], cmd='play 1 0')]
        first, last = original['rows'][0], original['rows'][-1]
        assert first['rewards'] == [dict(gold=gold, reward_type='GOLD'), dict(reward_type='CARD')]
        assert first['max_hp'] == 66 and first['hp'] == health and first['gold'] == last['gold'] == 0
        delta = 2 if branch == 'bowl' else 0
        assert last['hp'] - first['hp'] == last['max_hp'] - first['max_hp'] == delta
        assert len(last['deck']) - len(first['deck']) == int(branch == 'card')
        assert paired['original'] == sha(original_path) and paired['signature'] == result['signature']
        assert paired['matched'] and paired['first'] is None and paired['ended_on_record']
        assert all(check['equal'] and check['got'] == check['want'] for check in paired['checks'])
        comparisons += len(paired['checks'])
    return dict(signature=result['signature'], original_runs=2, comparisons=comparisons, natural=result)

def verify(root):
    result=verify_reward(root,enemy='Chosen',before_steps=302,gold=10,health=43,next_steps=345,next_floor=20)
    assert result['natural']['end']=='unsupported'
    assert result['natural']['gaps']==['reward_page_semantics_unverified']
    return result

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--evidence', type=Path, default=Path(__file__).resolve().parent)
    print(json.dumps(verify(cli.parse_args().evidence), indent=2))
