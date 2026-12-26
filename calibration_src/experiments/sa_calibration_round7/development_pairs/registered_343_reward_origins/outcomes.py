"""Cross-check individual repaired candidates from the 343 reward prefix to their own next endpoint."""
import gzip
import hashlib
import json
from pathlib import Path

EDITIONS={1750:'registered_bowl_elite_loot',3401:'registered_arena_rewards',3934:'registered_bottled_adventurer',
          4303:'registered_bark_bandits',4925:'registered_cauldron_elite_bowl',5192:'registered_mindbloom_guardian',
          5965:'registered_ectoplasm_city_rewards',6170:'registered_mango_bell',9102:'registered_strawberry_bell',
          9163:'registered_bowl_elite_loot'}

def results(root):
    evidence=[]
    for index,edition in sorted(EDITIONS.items()):
        original=json.loads((root/f'CASE_{index:04}.json').read_bytes())
        directory=root.parent/edition
        file=directory/f'ROUTE_{index}.json.gz';blob=file.read_bytes()
        row=json.loads(gzip.decompress(blob))
        natural=json.loads((directory/f'NATURAL_{index}.json').read_bytes())
        depth=len(original['route_actions'])
        assert original['job']['index']==index and row['actions'][:depth]==original['route_actions']
        assert row['seed']==original['job']['seed'] and row['strategy']==original['job']['strategy']
        assert row['process_rng']['process_initial_words']==original['job']['process_rng']['initial_words']
        assert row['determinism']['matched'] and row['trace_sha256']==row['determinism']['repeat_trace_sha256']
        assert natural['route']==hashlib.sha256(blob).hexdigest() and len(row['actions'])==natural['steps']>depth
        assert row['engine_floor']==natural['floor'] and row['reason']==natural['end']
        clean=natural['end']=='loss' and natural['incomplete']==0 and not natural['gaps'] and natural['first_partial'] is None and natural['first_semantic'] is None
        assert clean==(index!=3934)
        evidence.append(dict(index=index,original_reward_step=depth,edition=edition,signature=natural['signature'],
                             route=natural['route'],steps=len(row['actions']),floor=row['engine_floor'],
                             end=row['reason'],clean_natural_end=clean,gaps=natural['gaps']))
    return dict(source='registered_combat_and_merchant_gifts',distinct_cases=len(evidence),
                clean_ends_on_individual_candidates=sum(r['clean_natural_end'] for r in evidence),
                single_integrated_cohort=False,results=evidence)

if __name__=='__main__':
    print(json.dumps(results(Path(__file__).resolve().parent),indent=2))
