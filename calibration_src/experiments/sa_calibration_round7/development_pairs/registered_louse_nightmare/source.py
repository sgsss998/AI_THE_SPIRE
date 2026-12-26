"""Locate the same job and replay its actions from the signed combined edition."""
import gzip,json
from ..registered_wing_and_split import edition as baseline
from ..following_combat.capture import step
from ..following_combat.session import decision_pages
from .original import HERE
def case():
    p=next(HERE.parent.joinpath('registered_wing_and_split').glob('cohort/*/*/routes/9266.json.gz'))
    data=json.load(gzip.open(p))
    assert data['identity']['signature']==baseline.interface_signature().state_sha256
    return data['identity']['job'],data['row']['actions']
def start(module):
    job,actions=case();r=job['process_rng'];e=module.make_engine(process_words=r['initial_words'],purchase_sound=r['shop_pitch'])
    s=module.make_session(e);pages=decision_pages(s);f=s.reset(job['seed'])
    for a in actions[:-1]:f=step(s,f,a)
    return e,s,f,pages,actions[-1]
if __name__=='__main__':
    e,s,f,pages,a=start(baseline)
    def summary(x):return [x.page,x.engine_steps,list(x.action_gaps),[j for j,b in enumerate(x.supported_actions) if b],
                          [(j,q) for j,q in enumerate(x.state.vector[1003:1045]) if q]]
    print('PRE',[(n,summary(z)) for n,z in [('public',f),('source',pages._source),('current',pages._current)]],flush=True)
    p=pages._publish
    def sample(x):
        z=p(x);print('INNER',summary(x),summary(z),flush=True);return z
    pages._publish=sample;f=step(s,f,a);print('PUBLIC',summary(f),flush=True)
