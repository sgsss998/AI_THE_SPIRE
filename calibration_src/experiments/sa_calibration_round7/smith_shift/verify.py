from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import json
from experiments.sa_calibration_round5.replay import original_inputs
from experiments.sa_calibration_round6.reference import read,sha,write
from experiments.wing_removal_640.session import current_deck
from silent_env.runtime import StaleFrameError
from ..grids.verify import step
from ..triage import RUNS
from . import candidate
from .original import check as original

HERE=Path(__file__).resolve().parent


def work():
    res=next(p for p in (HERE.parent/'regression').glob('*/RESULT.json') if read(p)['edition']=='experiments.sa_calibration_round7.shrine_choices')
    for g,files in [('fixed704',[res.with_name('games.jsonl.gz')]),('discovery10000',sorted((RUNS/'discovery-r6').glob('shard-*.jsonl.gz')))]:
        for file in files:
            for line in gzip.open(file,'rt'):
                r=json.loads(line)
                if r['page']!='GRID_UNVERIFIED' or r['actions'][-1]!=110:continue
                if g=='fixed704' or 'REST_ROOM' in r['stop']['before']['scene']:yield g,r


def verify(job):
    group,r=job;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
    for a in r['actions'][:-1]:
        if not f.supported_actions[a]:return None
        f=step(s,f,a)
    if not f.supported_actions[110]:return None
    room=f;f=step(s,f,110)
    p=getattr(e,'_shifted_grid',None)
    if not p or p is not e._r7_picker or f.page!='PERMANENT_CARD_GRID':return None
    initial=f;cards=current_deck(e);positions=p.positions
    # Use a later duplicate when possible and verify all physical references before changing anything.
    chosen=next((j for j in reversed(p.selectable) if sum(c[:2]==cards[positions[j]][:2] for c in cards)>1),p.selectable[-1])
    expected=cards[positions[chosen]]
    assert tuple(int(f.state.vector[2684+j])-203 for j in range(len(positions)))==positions
    f=step(s,f,110+chosen)
    assert f.state.vector[28]==1 and f.state.vector[325+6*chosen]==1 and f.supported_actions[172] and f.supported_actions[173]
    assert step(s,f,173).state.vector==initial.state.vector
    f=s._latest
    disposed=None
    for slot in range(5):
        if f.supported_actions[105+slot]:
            disposed=(slot,int(f.state.vector[17+slot]));f=step(s,f,105+slot);break
    f=step(s,f,173)
    assert f.page==room.page and f.state.vector[:17]==room.state.vector[:17] and f.state.vector[22:898]==room.state.vector[22:898]
    assert current_deck(e)==cards and f.supported_actions[110]
    if disposed:assert not f.state.vector[17+disposed[0]]
    if not disposed:assert f.state.vector==room.state.vector and f.supported_actions==room.supported_actions
    try:step(s,initial,173)
    except StaleFrameError:pass
    else:raise AssertionError('Consumed campfire menu accepted twice')
    f=step(s,step(s,step(s,f,110),110+chosen),172)
    pos=positions[chosen];actual=current_deck(e)
    assert actual==cards[:pos]+((expected[0],expected[1]+1,*expected[2:]),)+cards[pos+1:]
    assert f.page=='PERMANENT_CARD_LEAVE' and f.supported_actions[171]
    f=step(s,f,171);assert f.state.vector[6]==5 and any(f.supported_actions)
    return dict(group=group,seed=r['seed'],physical_option=1,public_option=0,n=len(positions),chosen=chosen,
                deck_position=pos,card=e._source._backend.CARD_IDS[expected[0]-1],kept_discard=disposed,map=True)


def main():
    receipt=original()
    actual=original_inputs();capture=read(HERE.parent/'smith/RESULT.json')
    for r in capture['cases']:
        i=r['first_grid_input']
        assert r['raw_before']==actual[i-1]['before']['raw_hash']
        assert r['native_grid']==actual[i-1]['legal'] and r['native_preview']==actual[i]['legal']
        before=actual[i]['before']['raw']['game_state']['deck'];after=actual[i]['after']['raw']['game_state']['deck']
        slot=r['permanent_deck_index']
        assert before[slot]['uuid']==after[slot]['uuid']==r['native_actual_confirm_uuid'] and before[slot]['upgrades']+1==after[slot]['upgrades']
    with ProcessPoolExecutor(3) as workers: cases=[r for r in workers.map(verify,work()) if r]
    out=dict(original=receipt,natural_retail_smith_controls=capture['cases'],repaired=dict(Counter(r['group'] for r in cases)),
             distinct_discard_branches=sum(bool(r['kept_discard']) for r in cases),source_sha=sha(HERE/'session.py'),cases=cases)
    write(HERE/'RESULT.json',out);print(out['repaired'],out['distinct_discard_branches'])


if __name__=='__main__':main()
