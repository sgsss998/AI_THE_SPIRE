from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from random import Random
from ... import timed_offers
from ...episode import fingerprint,select
from ...bonfire_colorless.verify import keys,rejected
from ...grids.verify import step
from ..augmenter import candidate as cards
from . import sample,candidate,session
from experiments.wing_removal_640.session import current_deck

def trial(claim):
    module=candidate.wrap(cards.wrap(timed_offers));e,s,f=sample.at(module);original=current_deck(e);first=sample.observer().audit(e._source._env)
    assert f.page=='WHEEL_PLAY'; f=step(s,f,110);assert f.page=='WHEEL_SPIN' and sample.observer().audit(e._source._env)==first
    f=step(s,f,110);assert f.page=='WHEEL_RELIC_PRIZE' and f.state.vector[2970]==64 and f.state.vector[2977]==100
    f=step(s,f,110);assert f.page=='COMBAT_REWARD' and keys(f)==[110,171] and not f.action_gaps and f.policy_mask==f.supported_actions
    rid=session.prize.events.relic_id('TOXIC_EGG');base=tuple(session.prize.events.relics(f.state.vector));expected=base+(((rid,0),) if claim else ())
    cmd=[]
    if claim:
        f=step(s,f,110);cmd.append(110);assert keys(f)==[171] and not f.action_gaps and rejected(s,f,110)
    f=step(s,f,171);assert f.page=='WHEEL_RELIC_LEAVE' and keys(f)==[110] and not f.action_gaps
    f=step(s,f,110);assert f.state.vector[6]==5 and tuple(session.prize.events.relics(f.state.vector))==expected and current_deck(e)==original
    visits=Counter();rng=Random(sample.SEED);actions=[]
    while not f.done and f.state.vector[0]>0 and keys(f) and len(actions)<1500:
        visits[fingerprint(f)]+=1;a=select(f,keys(f),rng,'survival',visits);f=step(s,f,a);actions.append(a)
    return dict(claim=claim,seed=sample.SEED,edition=module.interface_signature().state_sha256,remaining_relics=expected,
            continued=dict(steps=len(actions),actions=actions,floor=int(f.state.vector[3]),hp=int(f.state.vector[0]),page=f.page,legal=keys(f),gaps=f.action_gaps,terminal=f.done))
if __name__=='__main__':
    with ProcessPoolExecutor(2) as p:sample.write(sample.HERE/'RESULTS.json',list(p.map(trial,[True,False])))
