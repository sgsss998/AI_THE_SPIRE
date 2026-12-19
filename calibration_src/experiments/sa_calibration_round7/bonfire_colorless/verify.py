"""Exercise every public physical row in the naturally reached v46 counterexample."""
from concurrent.futures import ProcessPoolExecutor
import json, gzip
from pathlib import Path
from experiments.sa_calibration_round6.reference import write,sha
from experiments.wing_removal_640.session import current_deck
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from ..grids.verify import step
from .. import targeted_hand_and_cage as prior
from . import candidate, session

HERE = Path(__file__).resolve().parent
SEED = 2710528183698877394
SHARD = HERE.parent/'runs/discovery-300-v46/shard-0001.jsonl.gz'
def record():
    with gzip.open(SHARD,'rt') as stream:
        return next(r for r in map(json.loads,stream) if r['seed']==SEED and r['strategy']=='explore')
def keys(f):
    return [i for i,on in enumerate(f.supported_actions) if on]
def march(m):
    e=m.make_engine()
    s=m.make_session(e)
    f=s.reset(SEED)
    for a in record()['actions'][:60]:
        f=step(s,f,a)
    return e,s,f
def rejected(s,f,a):
    try:step(s,f,a)
    except (StaleFrameError,UnverifiedSemanticsError):return True
    raise AssertionError('Invalid selection was accepted')
def check(i):
    e,s,f=march(candidate)
    assert f.page=='GRID' and keys(f)==list(range(110,123)) and f.policy_mask==f.supported_actions and not f.action_gaps
    cards=current_deck(e)
    options=e._inner._page.grid.options
    name,up,pos=options[i]
    assert f.state.vector[2684+i]==203+pos
    assert not f.supported_actions[173] and rejected(s,f,173) and rejected(s,f,123)
    old=f
    before=tuple(current_deck(e))
    preview=step(s,f,110+i)
    assert rejected(s,old,110+i) and keys(preview)==[172,173] and preview.state.vector[325+6*i]==1
    assert preview.engine_steps==f.engine_steps and before==current_deck(e)
    f=step(s,preview,173)
    assert f.state.vector==old.state.vector and f.engine_steps==old.engine_steps and current_deck(e)==before
    selected=step(s,f,110+i)
    f=step(s,selected,172)
    hp,maximum=old.state.vector[:2]
    expected={'basic':(hp,maximum),'common':(min(maximum,hp+5),maximum),'uncommon':(maximum,maximum)}[session.RARITY[name]]
    assert f.page=='GRID_RESULT' and keys(f)==[110] and f.policy_mask==f.supported_actions and not f.action_gaps
    assert f.state.vector[:3]==(*expected,old.state.vector[2]) and f.engine_steps==old.engine_steps+1
    assert current_deck(e)==cards[:pos]+cards[pos+1:] and f.state.vector[22]==len(cards)-1
    post=step(s,f,110)
    assert post.state.vector[6]==5 and post.state.vector[:3]==f.state.vector[:3] and keys(post) and post.engine_steps==f.engine_steps
    return dict(action=110+i,card=name,upgrade=up,deck_position=pos,rarity=session.RARITY[name],hp=expected,gold=f.state.vector[2],
                survived_deck_positions=[j for j in range(len(cards)) if j!=pos],preview_cancel_confirm_map=True)
def main():
    e,s,f=march(prior)
    assert keys(f)==list(range(110,119)) and f.policy_mask is None
    old=record()
    with ProcessPoolExecutor(3) as workers:
        rows=list(workers.map(check,range(13)))
    e,s,f=march(candidate)
    for a in old['actions'][60:]:
        assert f.supported_actions[a],(f.page,a)
        f=step(s,f,a)
    assert f.state.vector[0]==0
    write(HERE/'COUNTEREXAMPLE.json',dict(seed=SEED,source=SHARD.name,source_sha256=sha(SHARD),strategy='explore',
          prefix=old['actions'][:60],floor=4,original_physical_deck_positions=list(range(1,14)),excluded=[{'slot':0,'card':'AscendersBane'}],
          before=dict(actions=list(range(110,119)),hp=9,max_hp=66,gold=15),after=dict(actions=list(range(110,123)),checks=rows),
          old_full_unchanged_input=dict(total=len(old['actions']),loss=True,floor=f.state.vector[3],hp=f.state.vector[0]),signature=candidate.interface_signature().state_sha256))
    print(len(rows),len(old['actions']),f.state.vector[:6])
if __name__=='__main__':main()
