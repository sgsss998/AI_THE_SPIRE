"""Check the saved original-game, paired and seven natural replay records without launching the game."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

CASES = (3916, 3934, 5887, 7054, 9102, 9438, 9901)
BOTTLES = (3934, 7054)
GAME_JAR = '880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def validate(evidence, sources):
    cases = []
    signatures = set()
    pair_count = 0
    stage_count = 0
    for index in CASES:
        inp = evidence / f'INPUT_{index}.json'
        job = read(inp)
        route = evidence / f'ROUTE_{index}.json.gz'
        natural = read(evidence / f'NATURAL_{index}.json')
        trace = json.loads(gzip.decompress(route.read_bytes()))
        prefix = job['inputs']
        signatures.add(natural['signature'])
        assert trace['actions'][:len(prefix)] == prefix and prefix[-1] == 110
        assert natural['old_stop'] == len(prefix) and natural['steps'] == len(trace['actions']) > len(prefix)
        assert trace['strategy'] == job['job']['strategy'] and str(trace['seed']) == job['seed']
        assert natural['passed_chest'] and natural['route_sha256'] == sha(route)
        assert natural['end'] == trace['reason'] and natural['floor'] == trace['engine_floor']
        assert natural['incomplete'] == trace['incomplete_action_sets'] == 0
        assert trace['process_rng']['process_initial_words'] == job['job']['process_rng']['initial_words']
        assert trace['determinism']['matched'] and trace['determinism']['repeat_trace_sha256'] == trace['trace_sha256']
        branches = ['RELIC', 'SAPPHIRE_KEY'] + (['GRID'] if index in BOTTLES else [])
        for branch in branches:
            original = evidence / f'ORIGINAL_{index}_{branch}.json'
            actual = read(original)
            paired = read(evidence / f'PAIRED_{index}_{branch}.json')
            assert actual['index'] == paired['index'] == index
            assert actual['status'] == 'settled' and actual['source'] == GAME_JAR
            assert str(actual['seed']) == job['seed'] and actual['initial_state_sha256'] == sha(inp)
            assert all(sha(sources / p) == h for p,h in actual['fixture_sources'].items())
            first, opened = actual['rows'][:2]
            assert first['chest'] is False and first['rows'] == [] and first['target'] == 'open'
            assert opened['screen'] == 'COMBAT_REWARD'
            assert paired['branch'] == branch and paired['original_sha256'] == sha(original)
            assert paired['matched'] and paired['first_difference'] is None
            assert all(not item['different'] and item['model'] == item['original'] for item in paired['checks'])
            assert paired['signature'] == natural['signature']
            if branch == 'GRID':
                assert actual['last']['bottled'] and paired['checks'][-1]['stage'] == 'encoded bottle position'
            pair_count += 1
            stage_count += len(paired['checks'])
        cases.append({key:natural[key] for key in ('index','seed','old_stop','steps','floor','end','gaps')})
    controls = read(evidence / 'NEGATIVE.json')
    assert len(signatures) == 1
    assert len({(x['index'],x['change']) for x in controls}) == len(controls) == 15 and all(x['rejected'] for x in controls)
    return dict(signature=signatures.pop(), original_game_jar_sha256=GAME_JAR,
                controlled_original_runs=pair_count, matching_comparisons=stage_count,
                rejected_corruptions=len(controls), old_stops_crossed=len(cases),
                natural_losses=sum(x['end']=='loss' for x in cases),
                later_stops=sum(x['end']=='unsupported' for x in cases), cases=cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--sources', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    print(json.dumps(validate(args.evidence,args.sources),ensure_ascii=False,indent=2))
