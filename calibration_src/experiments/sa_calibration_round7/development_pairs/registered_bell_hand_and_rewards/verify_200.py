"""Cross-check the two compressed shards, all 200 registered assignments, and their deterministic replay receipts."""
import gzip,json
from collections import Counter
from pathlib import Path
from . import campaign,edition,cohorts
def run():
    files=campaign.files
    d=files.RUNS/'development-bell-hand-rewards-200'
    manifest=files.read(d/'manifest.json')
    sig=edition.interface_signature().state_sha256
    assert manifest['environment']==campaign.environment(edition.__name__)
    original=cohorts.read_source(manifest['replay_cohort'])
    assert manifest['jobs']==original['jobs'] and len(original['jobs'])==200
    record=files.read(d/'RESULT.json'); paths=sorted(d.glob('shard-*.jsonl.gz'))
    assert len(paths)==2 and record['completed']==200 and record['manifest_sha256']==files.sha(d/'manifest.json')
    rows=[]
    for path in paths:
        with gzip.open(path,'rt') as stream:group=[json.loads(s) for s in stream]
        assert len(group)==100
        rows.extend(group)
    for job,row in zip(manifest['jobs'],rows,strict=True):
        assert job['seed']==row['seed'] and row['determinism']['matched']
        assert campaign.receipt(row,job)==row['audited_process_sha256']
    counts=dict(Counter(row['reason'] for row in rows));partial=sum(row['incomplete_action_sets'] for row in rows)
    actions=sum(len(row['actions']) for row in rows)
    assert counts==record['outcomes']=={'loss':200} and not partial and actions==record['actions']==32670
    out=dict(signature=sig,manifest=files.sha(d/'manifest.json'),shards={p.name:files.sha(p) for p in paths},
        cases=len(rows),outcomes=counts,partial=partial,decisions=actions,maximum_floor=record['max_floor'])
    files.write(campaign.HERE/'DEVELOPMENT_200.json',out)
if __name__=='__main__':run()
