"""Replay the signed public episode from its recorded seed up to the original Golden Wing choice."""
import gzip,json
from .original import HERE,files,native
from ..registered_book_and_event_transforms import edition
from ..following_combat.capture import legal,step
from ...shop_range.followup import effects

SOURCE=HERE.parent/'registered_book_and_event_transforms'/'originals'/'25.json.gz'
def prepare(module=edition):
    report=json.loads(gzip.decompress(SOURCE.read_bytes()));engine=module.make_engine();s=module.make_session(engine);f=s.reset(report['seed'])
    for r in report['rows'][:231]:
        a=r['public_action']
        if a is not None:f=step(s,f,a)
    return engine,s,f
def snap(engine,f):
    v=f.state.vector;raw=engine._raw;physical=engine._source._env
    return dict(page=f.page,head=v[:32],rows=v[322:346],phase=v[2968:2985],
                legal=legal(f),gaps=f.action_gaps,steps=f.engine_steps,relics=effects.base.relics(v),
                rng=effects.reader().streams(physical)[0],bindings=[(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings])
def run():
    import os
    e,s,f=prepare();before=snap(e,f);f=step(s,f,111);after=snap(e,f);branches={}
    from ..act_two_registered_grids.paired import fork_test
    def try_action(a):
        result=step(s,f,a);out=snap(e,result)
        before=f.state.vector;after=result.state.vector
        out['changed']=[(lo,before[lo],after[lo]) for lo in range(len(before)) if before[lo]!=after[lo]]
        return out
    for a in (71,105,106):branches[str(a)]=fork_test(try_action,a)
    out=dict(parent=edition.interface_signature().state_sha256,source=files.sha(SOURCE),opening=before,old_result=after,branches=branches)
    files.write(HERE/'BASELINE.json',out);print([(k,q['head'][17:19],q['rng']) for k,q in branches.items()],flush=True)
if __name__=='__main__':run()
