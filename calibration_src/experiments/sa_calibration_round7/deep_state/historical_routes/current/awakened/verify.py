"""Strike each surviving original monster and certify the defeated cultist cannot be targeted."""
from hashlib import sha256
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ....endgame_search.tournament import at,step,read,write
from . import candidate,session
HERE=Path(__file__).resolve().parent
def run():
    row=read(HERE.parent/'dagger-tactical-route.json');records=[]
    for action,slot in ((10,0),(30,2)):
        e,s,f=at(candidate,row['seed'],row['actions']);v=f.state.vector;before=session.fight.r3.ordinary.rows(v)
        assert f.policy_mask==f.supported_actions and {i for i,x in enumerate(f.supported_actions) if x}=={1,2,10,30,170}
        assert [x[1] for x in before[:3]]==[44,0,320] and not f.supported_actions[20]
        assert v[12:15]==(1,1,1) and v[0]==46 and v[1253]>0 and e._source._backend.CARD_IDS[int(v[1253])-1]=='Sucker Punch'
        f=step(s,f,action);after=session.fight.r3.ordinary.rows(f.state.vector)
        assert after[slot][1]==before[slot][1]-7 and after[slot][session.fight.STATUS['WEAK']]==before[slot][session.fight.STATUS['WEAK']]+1
        assert all(x[1]==y[1] for j,(x,y) in enumerate(zip(before,after)) if j!=slot)
        assert f.state.vector[0]==46 and not any(f.supported_actions[20:30])
        records.append(dict(action=action,target=slot,old_hp=[z[1] for z in before[:3]],new_hp=[z[1] for z in after[:3]],old_weak=before[slot][session.fight.STATUS['WEAK']],new_weak=after[slot][session.fight.STATUS['WEAK']]))
    classes=('monsters.beyond.AwakenedOne','cards.green.SuckerPunch','helpers.MonsterHelper')
    raw=dump(classes);keys={}
    for label,head,need in ((classes[0],'damage(',('halfDead',)),(classes[1],'use(',('DamageAction','WeakPower'))):
        method,data=next((k,v) for k,v in raw[label].items() if k.startswith(head));assert all(any(s in l for l in data) for s in need)
        keys[label+'.'+method]=sha256('\n'.join(data).encode()).hexdigest()
    write(HERE/'RESULT.json',dict(seed=row['seed'],prefix=len(row['actions']),source='dagger-tactical-route.json',original=RETAIL,methods=keys,
        branches=records,source_sha256=sha256((HERE/'session.py').read_bytes()).hexdigest()))
if __name__=='__main__':run()
