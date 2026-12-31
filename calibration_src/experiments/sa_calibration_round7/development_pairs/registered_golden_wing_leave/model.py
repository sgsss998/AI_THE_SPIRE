"""Run each physical inventory input on an independent copy of the exact same public event."""
from . import candidate,source,session
from .original import HERE,files
from ..act_two_registered_grids.paired import fork_test
from ..registered_bowl_following import session as supplies
from ..registered_elite_generation import pair as old

def shot(e,f):
    v=f.state.vector;rel=old.chest.core_pools()[0]
    return dict(screen='MAP' if v[6]==5 else 'EVENT',page=f.page,hp=v[0],max_hp=v[1],floor=v[3],gold=v[2],
        belt=[old.chest.POTIONS.get(int(x),'Potion Slot') for x in v[17:17+int(v[16])]],
        deck=[[e._source._backend.CARD_IDS[i-1],u] for i,u in supplies.GAME.deck(v)],
        relics=[[rel[old.chest.REL[r]],n-1] for r,n in supplies.GAME.relics(v)],rng=session.stream(e),
        ids=source.legal(f),gaps=list(f.action_gaps),physical=f.engine_steps)

def branch(name,e,s,f):
    bodies=[shot(e,f)];audits=[]
    def take(a,frame):
        result=source.step(s,frame,a)
        assert s.real_action_mask(frame_id=result.frame_id)==result.policy_mask
        audits.append(([x for x in candidate.checks.audit_frame(result)],[x for x in candidate.checks.audit_transition(frame,a,result)]))
        assert audits[-1]==([],[]),audits[-1]
        bodies.append(shot(e,result));return result
    if name!='leave':f=take({'brew':71,'first':105,'second':106}[name],f)
    take(110,f);return dict(states=bodies,audits=audits)
def run():
    e,s,opening=source.prepare(candidate);assert session.selected(e,s._wing_raw,111)
    f=source.step(s,opening,111);assert f.page==session.PAGE and not candidate.checks.audit_transition(opening,111,f)
    assert not candidate.checks.audit_frame(f) and s.real_action_mask(frame_id=f.frame_id)==f.policy_mask
    results={n:fork_test(branch,n,e,s,f) for n in ('brew','first','second','leave')}
    files.write(HERE/'MODEL.json',dict(signature=candidate.interface_signature().state_sha256,parent=candidate.parent.interface_signature().state_sha256,
                             cases=results,entry=shot(e,f),negative_stale=opening.frame_id!=f.frame_id))
    print([(n,[(r['page'],r['belt']) for r in k['states']]) for n,k in results.items()],flush=True)
if __name__=='__main__':run()
