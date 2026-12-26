"""Replay the registered jobs with the original policy, including the independent same-input repeat."""
import gzip,json
from . import edition,source
from ..casualty_and_endgame import campaign

def run():
    results=[]
    for idx in (566,1054,759,1034,939,1047):
        data=source.campaign.read(source.HERE/f'CASE_{idx}.json');job=data['job'];prefix=data['prefix']
        _,encoded=campaign.run_job(job,edition.__name__,2000);row=json.loads(encoded)
        actions=row['actions']
        assert actions[:len(prefix)]==prefix and row['determinism']['matched']
        assert row['determinism']['repeat_trace_sha256']==row['trace_sha256']
        with gzip.GzipFile(filename=str(source.HERE/f'RUN_{idx}.json.gz'),mode='wb',mtime=0) as g:g.write(encoded.encode() if isinstance(encoded,str) else encoded)
        results.append(dict(index=idx,seed=job['seed'],strategy=job['strategy'],signed_edition=edition.interface_signature().state_sha256,
            old_inputs=len(prefix),inputs=len(actions),passed_original_stop=len(actions)>len(prefix),floor=row['engine_floor'],
            reason=row['reason'],cause=row['cause'],partial=row['incomplete_action_sets'],semantics=row['semantic_counts'],
            actions_after_prefix=actions[len(prefix):],trace=row['trace_sha256'],process=row['audited_process_sha256'],repeat=row['determinism']))
        source.campaign.write(source.HERE/'NATURAL.json',results)
        print(idx,len(actions),row['engine_floor'],row['reason'],row['cause'],row['incomplete_action_sets'],flush=True)
if __name__=='__main__':run()
