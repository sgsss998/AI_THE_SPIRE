"""Recover the signed physical pre- and post-Horn observations from the current edition."""
from pathlib import Path
import gzip,json
from ..registered_wing_and_split import run as previous
from ..following_combat.capture import replay,step
from ..registered_death_lifecycle import horn
from ..registered_liquid_return_family.source import snapshot

HERE=Path(__file__).resolve().parent
def source():
    paths=list((previous.HERE/'cohort'/previous.edition.interface_signature().state_sha256).rglob('2651.json.gz'))
    assert len(paths)==1
    return json.load(gzip.open(paths[0]))

def run():
    data=source();j=data['identity']['job'];a=data['row']['actions']
    e,s,f=replay(previous.edition,j,a[:-1]);env=e._source._env;prior=env.clone();raw=e._raw
    eid,=[b.simulator_id for b in raw.bindings if b.policy_id==a[-1]]
    print('before',f.page, f.action_gaps, f.engine_steps,a[-1],eid)
    post=step(s,f,a[-1]);raw=e._raw
    print('after',post.page,post.action_gaps,post.engine_steps,[(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings],flush=True)
    for v in (prior,env):
        print('inspect',horn.family.r3.ordinary.observer().inspect(v))
    print('horn',horn.result(e,(prior.clone(),f,eid,0),env),flush=True)
if __name__=='__main__':run()
