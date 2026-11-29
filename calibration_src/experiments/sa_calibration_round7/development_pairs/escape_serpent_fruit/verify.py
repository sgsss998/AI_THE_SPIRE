"""Replay the unmodified retained run and compare each independently chosen bottle action with the original."""
from pathlib import Path
from collections import Counter
from . import candidate,original as retail
from .sample import base,campaign,original,replay,step,legal,HERE
from experiments.wing_removal_640.session import current_deck
from silent_env.runtime import StaleFrameError
from ...shop_range.audit import POT,REL


def observe(e,s,f):
    v=f.state.vector
    assert s.real_action_mask(frame_id=f.frame_id)==f.policy_mask
    return dict(page=f.page,floor=int(v[3]),hp=list(v[:2]),gold=int(v[2]),belt=[POT.get(b,'Potion Slot') for b in v[17:19]],
                deck=[[e._source._backend.CARD_IDS[int(x[0])-1],int(x[1])] for x in current_deck(e)],
                choices=legal(f),gaps=list(f.action_gaps),engine_steps=f.engine_steps)


def compare(now,raw,scene):
    assert now['deck']==[c[1:] for c in raw['deck']] and now['gold']==raw['gold'] and now['hp']==raw['hp']
    translated={'FRUIT_JUICE':'Fruit Juice','SMOKE_BOMB':'SmokeBomb'}
    assert [translated.get(x,x) for x in now['belt']]==[r[0] for r in raw['belt']]
    if now['page'] in ('COMBAT_REWARD','SERPENT_ACCEPTED_CONTINUE','SERPENT_LEAVE'):
        required={171 if now['page']=='COMBAT_REWARD' else 110}
        for j,(_,use,drop) in enumerate(raw['belt']):
            if use:required.add(70+j)
            if drop:required.add(105+j)
        assert now['choices']==sorted(required) and not now['gaps'],(now,required)
    return now


def branch(module,inputs,job,scene,op):
    receipt=campaign.read(HERE/f'ORIGINAL_{scene}_{op}.json');start=48 if scene=='smoke' else 50
    e,s,f=replay(module,job,inputs[:start]);rows=receipt['rows'][1:] if scene=='smoke' else receipt['rows']
    checked=[];stale=False
    for row in rows:
        checked.append(compare(observe(e,s,f),row,scene))
        cmd=row.get('sent')
        if cmd is None:break
        if cmd.startswith('potion'):aid=71 if ' use ' in cmd else 106
        elif cmd=='proceed':aid=171
        else:aid=110+int(cmd.split()[-1])
        previous=f;f=step(s,f,aid)
        if cmd.startswith('potion'):
            try:step(s,previous,aid)
            except StaleFrameError:stale=True
            else:raise AssertionError('Expired bottle accepted a second time')
    assert stale and checked[-1]['floor']==checked[0]['floor'] and f.state.vector[6]==5
    return dict(scene=scene,op=op,retail_source=campaign.sha(HERE/f'ORIGINAL_{scene}_{op}.json'),frames=checked,stale_rejected=stale)


def main():
    row,job=original();m=candidate.wrap(base);a=row['actions'];e,s,f=replay(m,job,[])
    reference,ref_s,ref=replay(base,job,[]);improved=[];old_gaps=[];new_gaps=[]
    for i,action in enumerate(a+[None]):
        assert f.state.vector==ref.state.vector and f.done==ref.done and f.engine_steps==ref.engine_steps and f.page==ref.page
        if f.action_gaps:new_gaps.append(i)
        if ref.action_gaps:old_gaps.append(i)
        if legal(f)!=legal(ref):improved.append([i,legal(ref),legal(f)])
        if action is not None:f=step(s,f,action);ref=step(ref_s,ref,action)
    assert f.done and old_gaps==[48,51,52] and not new_gaps and [x[0] for x in improved]==old_gaps
    trip=dict(inputs=len(a),frames=len(a)+1,dimension=len(f.state.vector),actions=len(f.supported_actions),
              final=dict(page=f.page,hp=f.state.vector[0],floor=f.state.vector[3]),improved=improved,old_gaps=old_gaps,new_gaps=new_gaps)
    campaign.write(HERE/'FIXED.json',trip);print('fixed',trip,flush=True)
    branches=[]
    for scene,op in [('continue','use'),('continue','discard'),('leave','use'),('leave','discard'),('decline','discard'),('smoke','use'),('smoke','discard')]:
        branches.append(branch(m,a,job,scene,op));print(scene,op,flush=True)
    campaign.write(HERE/'BRANCHES.json',dict(branches=branches,frame_pairs=sum(len(x['frames']) for x in branches),signature=m.interface_signature().state_sha256))

if __name__=='__main__':main()
