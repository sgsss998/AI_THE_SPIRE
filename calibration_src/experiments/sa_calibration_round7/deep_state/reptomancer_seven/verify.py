from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL
from ..gremlin_leader.original import execute
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...double_split.coordinates import rows,decode
from . import candidate
from .session import history,groups,family

HERE=Path(__file__).resolve().parent

def run():
    java=execute(HERE/'RetailDaggerOrder.java','RetailDaggerOrder',('actions.common.SpawnMonsterAction','monsters.beyond.SnakeDagger'))
    original=[x.split('\t')[2:] for x in java.splitlines() if x.startswith('BODY\t')]
    assert len(original)==7 and [i for i,(name,dead) in enumerate(original) if dead=='true']==[1,3,5,6]
    q=read(SEARCH/'health/after-retained-dagger.json');samples=[]
    for choice in (10,30,50):
        e,s,f=at(candidate,q['seed'],q['actions']);z=rows(f);v=f.state.vector;legal=[i for i,on in enumerate(f.supported_actions) if on]
        assert v[1770]==7 and [r[1:3] for r in z]==[(22,25),(0,22),(127,194),(0,23),(22,25),(0,24),(0,20)]
        assert all(not addr or z[addr.target][6] for a in legal if (addr:=decode(a))) and s.real_action_mask(frame_id=f.frame_id)==f.supported_actions
        target=decode(choice).target;g=step(s,f,choice);new=rows(g)
        power=family.STATUS['CORPSE_EXPLOSION'];poison=family.STATUS['POISON']
        assert [i for i in range(7) if new[i][power]!=z[i][power]]==[target]
        assert new[target][power]==z[target][power]+1 and new[target][poison]==z[target][poison]+6
        samples.append(dict(action=choice,target=target,prior_poison=z[target][poison],next_poison=new[target][poison]))
    assert groups([-1,2]) is None and history(None,None,[1,-1,2,3,4,-1,-1],None,None) is None
    finish=read(SEARCH/'health/after-seven-daggers.json')
    assert finish['independent_replay'] and finish['end']['hp']==0 and finish['end']['done']
    write(HERE/'RESULT.json',dict(retail=RETAIL,seed=q['seed'],prefix=len(q['actions']),native_bodies=original,legal=legal,
                                 independent_targets=samples,actual_ending=finish['end'],inputs=len(finish['actions'])))
if __name__=='__main__':run()
