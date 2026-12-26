"""Re-run the unchanged registered development policy and its true independent deterministic repeat."""
import gzip,json
from . import edition,original
from ..casualty_and_endgame import campaign

def run():
    case=original.campaign.read(original.SOURCE);job=case['job'];prefix=case['actions']
    _,data=campaign.run_job(job,edition.__name__,2000);r=json.loads(data)
    assert r['actions'][:len(prefix)]==prefix and len(r['actions'])>len(prefix)
    assert r['determinism']['matched'] and r['determinism']['repeat_trace_sha256']==r['trace_sha256']
    with gzip.GzipFile(filename=str(original.HERE/'RUN.json.gz'),mode='wb',mtime=0) as g:g.write(data.encode() if isinstance(data,str) else data)
    out=dict(seed=job['seed'],strategy=job['strategy'],parent=case['signature'],signature=edition.interface_signature().state_sha256,
        old_inputs=len(prefix),inputs=len(r['actions']),extra=r['actions'][len(prefix):],reason=r['reason'],floor=r['engine_floor'],
        cause=r['cause'],stop=r['stop'],partial=r['incomplete_action_sets'],first_partial=r['first_partial'],semantic=r['semantic_counts'],
        repeat=r['determinism'],process=r['audited_process_sha256'],trace=r['trace_sha256'])
    original.campaign.write(original.HERE/'NATURAL.json',out);print(out['inputs'],out['floor'],out['reason'],out['cause'],out['partial'])
if __name__=='__main__':run()
