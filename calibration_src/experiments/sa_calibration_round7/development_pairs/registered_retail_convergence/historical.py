"""Check four previously independent menu repairs with one fully composed environment."""
from concurrent.futures import ProcessPoolExecutor
import json
from . import campaign

JOBS = {
    'registered_ectoplasm_rewards/CASE.json': (3515,444,20),
    'registered_fruit_reward/CASE.json': (4151,507,33),
    'registered_tenth_rewards/CASE.json': (1096,506,28),
    'registered_boss_relic_offers/INPUT_2505.json': (2505,716,33),
}

def run_case(item):
    relative,(index,expected_decisions,floor) = item
    path = campaign.HERE.parent/relative
    job = campaign.files.read(path)['job']
    assert job['index'] == index
    idx,encoded = campaign.worker(job,campaign.DEFAULT,2000)
    row = json.loads(encoded)
    assert idx == index and row['determinism']['matched']
    assert row['audited_process_sha256'] == campaign.receipt(row,job)
    result = dict(index=index,seed=job['seed'],source=relative,source_sha256=campaign.files.sha(path),
        reason=row['reason'],decisions=len(row['actions']),legacy_decisions=expected_decisions,
        floor=row['engine_floor'],legacy_floor=floor,gaps=row['incomplete_action_sets'],
        deterministic=row['determinism']['matched'],semantic_counts=row['semantic_counts'],process=row['audited_process_sha256'])
    return result

def run():
    from . import edition
    with ProcessPoolExecutor(2) as pool:
        results=list(pool.map(run_case,JOBS.items()))
    campaign.files.write(campaign.HERE/'HISTORICAL.json',dict(signature=edition.interface_signature().state_sha256,cases=results))
    for r in results:
        print(r,flush=True)
        assert r['reason']=='loss' and r['gaps']==0 and not r['semantic_counts']
        assert (r['floor'],r['decisions'])==(r['legacy_floor'],r['legacy_decisions']),r

if __name__=='__main__':run()
