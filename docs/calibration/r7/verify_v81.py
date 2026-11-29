"""Verify the replayed branches and directed trials by reading their published source records."""
from hashlib import sha256
from pathlib import Path
import gzip,json

docs=Path(__file__).resolve().parent
code=docs.parents[2]/'calibration_src/experiments/sa_calibration_round7'
def read(p):return json.loads((docs/p).read_bytes())
def verify():
    matching=Path('development_pairs/matching_inventory')
    manifest=read(matching/'PUBLIC_FILES.json')
    assert manifest['sorted_file_count']==len(manifest['files'])==191
    for rel,want in manifest['files'].items():
        p=next(base/matching/rel for base in (docs,code) if (base/matching/rel).is_file())
        assert sha256(p.read_bytes()).hexdigest()==want
    summary=read(matching/'SUMMARY.json')
    assert (summary['controlled_original_positions'],summary['controlled_original_inputs'],summary['simulator_ordered_first_pairs'])==(38,166,5016)
    assert summary['new_from_start_outcomes']=={'loss':34,'unsupported':4}
    fixed=read('physical-v80-regression/RESULT.json')
    caps=read('physical-v80-regression/CONTINUED_CAPS.json')
    data=(docs/'physical-v80-regression/games.jsonl.gz').read_bytes()
    assert sha256(data).hexdigest()==fixed['archive_sha256']==caps['original_archive_sha256']
    assert len(gzip.decompress(data).splitlines())==704 and fixed['summary']['outcomes']=={'loss':693,'cap':11}
    assert fixed['summary']['deaths_with_partial_action_sets']==12 and caps['naturally_completed']==11
    assert all(r['outcome']=='loss' for r in caps['cases'])
    version='1c5deeb2fa6bbd11649a8a28dbb123c30e324e65dd96b1f09e80361607a075e5'
    collision=read('development_pairs/v81/MODEL.json')
    assert collision['new_signature']['state_sha256']==version and collision['changed_coordinates']==[3445]
    assert collision['actions_exact'] and collision['positive_and_negative'] and collision['natural_prefix']==1140
    rewards=read('development_pairs/v81/REWARD_CONTROLS.json')
    assert rewards['signature']==version and len(rewards['cases'])==6
    for r in rewards['cases']:
        path=docs/'development_pairs/reward_cohort'/f"RETAIL_{r['index']}_{r['action']}.json"
        assert sha256(path.read_bytes()).hexdigest()==r['source_sha256'] and r['new_offered']
        if r['action']=='RELIC':assert len(r['negative_offsets'])==9
    runs=read('development_pairs/reward_cohort/RECHECKED.json')['cases']
    assert len(runs)==16 and sum(not x['result']['flagged'] for x in runs)==9
    print('Verified v81 state collision and six actual reward choices, 38 original boards, and 704 v80 endings.')
if __name__=='__main__':verify()
