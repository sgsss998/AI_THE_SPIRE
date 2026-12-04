"""Compare recorded retail route, map overlays and the collision between two different pending chests."""
from hashlib import sha256
import json
from .. import context as c
from . import candidate,session

def digest(a):
    return sha256(json.dumps(a,separators=(',',':')).encode()).hexdigest()

def run():
    ed=candidate.wrap(c.base)
    route=next(r for r in c.routes() if r['seed']==4000025)
    raw=c.campaign.read(c.HERE/'CAULDRON_ORIGINAL.json')
    captured=raw['receipts']
    branch_checks=[]
    maps=[]
    for left in (3,2):
        engine,owner,frame=c.at(route,ed)
        steps=[]
        seq=[71,105] if left==3 else [71,105,110,105]
        for a in seq+[171,176,110,171,110]:
            prior=frame
            ri=prior.state.vector[-6:]
            assert a in c.legal(prior) and not prior.action_gaps and owner.real_action_mask(frame_id=prior.frame_id)==prior.supported_actions
            frame=c.step(owner,prior,a);v=frame.state.vector
            assert not ed.checks.audit_frame(frame) and not ed.checks.audit_transition(prior,a,frame)
            steps.append(dict(action=a,page=frame.page,room_type=v[6],floor=v[3],hp_max_gold=v[:3],belt=v[17:19],
                              remembered=v[-6:],shown=[v[k:k+6] for k in range(322,706,6) if v[k]],actions=c.legal(frame)))
            if a==171 and len(steps)==len(seq)+1:
                maps.append(dict(old_s=v[:-6],new_s=v,legal=c.legal(frame),remaining=left))
            if a==176:
                assert tuple(v[k+1] for k in range(322,706,6) if v[k]==3)==tuple(q for q in ri[1:] if q)
        assert frame.state.vector[3]==3 and frame.state.vector[-6:]==(0,)*6
        branch_checks.append(dict(remaining=left,decisions=steps))
    a,b=maps
    diffs=[i for i,(x,y) in enumerate(zip(a['old_s'],b['old_s'])) if x!=y]
    assert a['legal']==b['legal'] and a['new_s']!=b['new_s']
    # The original first drink, discard, proceed, return and claim appear after the purchase and two earlier claims.
    original=captured[-6:]
    sim=branch_checks[0]['decisions'][:5]
    assert original[0]['sent']=='potion use 1' and original[-1]['screen']=='COMBAT_REWARD' and len(original[-1]['items'])==2
    for obs,step in zip(original[1:],sim,strict=True):
        assert list(step['hp_max_gold'])==[obs[k] for k in ('hp','max','gold')]
        assert all((a==0)==(b[0]=='Potion Slot') for a,b in zip(step['belt'],obs['belt']))
        assert (obs['screen']=='MAP')==(step['room_type']==5)
        if obs['screen']=='COMBAT_REWARD':assert len(obs['items'])==len(step['shown'])
    c.campaign.write(session.HERE/'RESULT.json',dict(seed=4000025,source=c.campaign.sha(c.HERE/'CAULDRON_ORIGINAL.json'),
                observed_actions=5,cases=branch_checks,old_vector_differences=diffs,
                equal_old_vectors=a['old_s']==b['old_s'],maps=[dict(remaining=m['remaining'],old_sha256=digest(m['old_s']),new_sha256=digest(m['new_s']),actions=m['legal']) for m in maps]))
    print('paired',len(sim),'map prefix differences',diffs)
if __name__=='__main__':run()
