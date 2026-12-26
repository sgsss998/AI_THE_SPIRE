"""Test two real-game shop forks and the original step-error in the same release."""
import gzip
import json
from importlib import import_module
from pathlib import Path
from ... import campaign
from ..following_combat.capture import replay,step
from ..combined_hand_and_sear import native_compare,campaign as workers
from ..elite_modifiers.paired_orders import POTIONS
from ..retail_bowl_binding.verify import compare_game
from ...wall.verify import legal
from . import edition,original,candidate
from .session import physical_receipt
HERE=Path(__file__).resolve().parent

def shop_state(e,f,snap):
    basic=compare_game(e,f,snap)
    v=f.state.vector
    game=snap['raw']['game_state']
    belt=[POTIONS[n] if n else 'Potion Slot' for n in v[17:17+int(v[16])]]
    assert belt==[p['id'] for p in game['potions']]
    expected=sorted((p['id'],p['price']) for p in game['screen_state']['potions'])
    slots=sorted((POTIONS[v[k+1]],int(v[k+3])) for k in range(322,706,6) if v[k]==3)
    assert slots==expected
    return dict(**basic,belt=belt,shelf_potions=slots)

def original_fork(slot):
    proof=campaign.read(HERE/f'ORIGINAL_{slot}.json')
    path=HERE/proof['archive']
    assert campaign.sha(path)==proof['archive_sha256']
    stored=[json.loads(l) for l in gzip.decompress(path.read_bytes()).splitlines()]
    e=edition.make_engine(original_sources=[])
    s=edition.make_session(e);f=s.reset(proof['seed']%(1<<64))
    old=campaign.read(original.SOURCE/'COMPARISON.json')
    for r in old['rows'][:proof['prefix']]:
        if r['status']=='presentation_ack' and r['public_action'] is None:continue
        assert r['status']=='executed'
        f=step(s,f,r['public_action'])
    receipts=[]
    for r in stored[proof['prefix']:]:
        before=shop_state(e,f,r['before'])
        viewed=candidate.trim(f)
        action,_=native_compare.original_action(r,viewed,e)
        assert native_compare.model_to_original(action,r,viewed,e)==r['command'] and action in legal(f)
        f=step(s,f,action)
        after=shop_state(e,f,r['after'])
        receipts.append(dict(index=r['index'],command=r['command'],action=action,before=before,after=after))
    return dict(slot=slot,source=proof['archive_sha256'],checked=receipts)

def historical():
    from silent_env.interface import InterfaceMismatch
    from ...episode import fingerprint
    row=campaign.read(HERE/'COUNTEREXAMPLE.json');job=row['job']
    assert job['seed']==8835333787821261963 and row['next_action']==105
    _,old_session,old=replay(import_module(row['old_edition']),job,row['actions'])
    assert fingerprint(old).hex()==row['before']['sha256']
    try:step(old_session,old,row['next_action'])
    except InterfaceMismatch as err:assert type(err).__name__+': '+str(err)==row['exception']
    else:raise AssertionError('Expected the archived shop discard failure')
    branches=[]
    for slot in (0,1):
        e,s,f=replay(edition,job,row['actions'])
        a=105+slot
        assert f.page=='SHOP_SCREEN' and a in legal(f) and not f.action_gaps
        v=e._inner._parent.state.vector
        sim=e._source._env.clone()
        assert sim.step(75+slot)
        predicted=tuple(sim.observe())
        assert physical_receipt(v,predicted,slot)
        for pos in (0,2,17+1-slot,322+6*10+1,322+6*10+3,322+6*10+5,706):
            changed=list(predicted);changed[pos]+=1
            assert not physical_receipt(v,changed,slot)
        f=step(s,f,a)
        assert f.page=='SHOP_SCREEN' and not f.action_gaps and 110 in legal(f)
        assert physical_receipt(v,e._inner._parent.state.vector,slot)
        f=step(s,f,110)
        assert f.state.vector[2]==0 and f.state.vector[17+slot]==v[322+6*10+1]
        assert f.state.vector[17+1-slot]==v[17+1-slot]
        branches.append(dict(discard=a,opened=110,paid=54,belt=f.state.vector[17:19]))
    _,encoded=workers.run_job(job,edition.__name__,2000)
    newer=json.loads(encoded)
    assert newer['actions'][:len(row['actions'])+1]==row['actions']+[105]
    assert newer['determinism']['matched'] and newer['exception'] is None
    return dict(index=5003,seed=job['seed'],process=job['process_rng'],original_trace=row['old_trace'],cause=row['exception'],
        actions_to_first_issue=len(row['actions'])+1,branches=branches,negative_controls=14,after=dict(reason=newer['reason'],
        decisions=len(newer['actions']),floor=newer['summary_floor'],issues=newer['cause'],trace=newer['trace_sha256']))

def run():
    results=dict(edition=edition.interface_signature().state_sha256,original_forks=[original_fork(i) for i in (0,1)],historical=historical())
    campaign.write(HERE/'RESULT.json',results)
    print(results['historical'],flush=True)
if __name__=='__main__':run()
