"""Compare the registered incomplete frame, the shrine-only release, and the candidate at all 838 boundaries."""
import sys
from . import source,edition
from ..registered_discovery_repairs import edition as baseline
from ..registered_shrine_upgrade import edition as shrine
from ...deep_state.natural.run import step

def opened(module):
    s=source.read();engine=module.make_engine();session=module.make_session(engine);f=session.reset(s['seed'],ascension=20,final_act=True)
    for a in s['prefix']:f=step(session,f,a)
    return engine,session,f

def run():
    r=source.read();plan=source.campaign.read(source.arena.HERE/'ACT4_FURTHEST.json')
    observed=[]
    for module in (baseline,shrine,edition):
        e,s,f=opened(module);frames=[]
        for at,a in enumerate(r['operations'],328):
            assert f.supported_actions[a]
            frames.append(dict(step=at,page=f.page,rights=[i for i,b in enumerate(f.supported_actions) if b],gaps=f.action_gaps,complete=f.policy_mask is not None))
            f=step(s,f,a)
        observed.append(dict(module=module.__name__,signature=module.interface_signature().state_sha256,frames=frames))
    assert observed[0]['frames'][1]['gaps'] and observed[1]['frames'][1]['gaps']
    assert all(not f['gaps'] and f['complete'] for f in observed[2]['frames'])
    for section in observed:assert section['frames'][1]['rights']==r['registered']['rights']
    gaps=[];e=edition.make_engine();s=edition.make_session(e);f=s.reset(r['seed'],ascension=20,final_act=True)
    for at,a in enumerate([*plan['actions'],None]):
        if f.policy_mask is None or f.action_gaps:gaps.append(dict(step=at,gaps=f.action_gaps))
        if a is not None:
            assert f.supported_actions[a]
            f=step(s,f,a)
    assert f.done and f.state.vector[:5]==(31,66,74,56,4)
    assert [g['step'] for g in gaps]==[266,267,268]
    source.campaign.write(source.HERE/'ROUTE_RECHECK.json',dict(versions=observed,ending=list(f.state.vector[:5]),audited_states=838,steps=837,partial_boundaries=gaps))
    print([(c['module'].split('.')[-2],c['frames'][1]['complete']) for c in observed],gaps,flush=True)
if __name__=='__main__':run()
