"""Replay the original public survival policy twice, from Neow to its natural endpoint."""
import gzip
import json
from . import edition, source
from ..joint_discovery_replay import campaign as runner

def run():
    job, old = source.inputs()
    _, payload = runner.run_job(job, edition.__name__, 2000)
    new = json.loads(payload)
    assert new['determinism']['matched'] and new['determinism']['repeat_trace_sha256'] == new['trace_sha256']
    assert new['actions'][:82] == old['actions'][:82]
    archive = source.HERE/'natural-4939.json.gz'
    archive.write_bytes(gzip.compress(payload.encode(), mtime=0))
    divergence = next((i for i,(old_a,new_a) in enumerate(zip(old['actions'],new['actions'])) if old_a!=new_a), None)
    def result(row):
        return dict(floor=row['engine_floor'],outcome=row['reason'],actions=len(row['actions']),
                    incomplete=row['incomplete_action_sets'],trace=row['trace_sha256'],cause=row['cause'])
    report = dict(index=4939,seed=job['seed'],policy=job['strategy'],
        signature=edition.interface_signature().state_sha256,previous=result(old),candidate=result(new),
        first_different_action=divergence,archive=archive.name,archive_sha256=source.campaign.sha(archive))
    source.campaign.write(source.HERE/'NATURAL.json',report)
    print(report,flush=True)
    assert new['reason'] in ('loss','win') and new['incomplete_action_sets']==0
if __name__ == '__main__':run()
