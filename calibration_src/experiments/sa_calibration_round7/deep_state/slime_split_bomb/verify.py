from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from . import candidate
from .session import native,BOMB

HERE=Path(__file__).resolve().parent

def run():
    seed=7311000000000000055;q=read(SEARCH/'health'/f'zero-prefix-portfolio-{seed}.json')
    assert q['end']['legal']==[] and q['actions'][-1]==170
    names=('monsters.exordium.SlimeBoss','actions.common.SuicideAction','monsters.AbstractMonster')
    java=dump(names);turn=java[names[0]]['takeTurn()V'];death=java[names[2]]['die(Z)V']
    kill=next(i for i,z in enumerate(turn) if 'SuicideAction.<init>' in z)
    assert 'ICONST_0' in turn[kill-1] and any('SpawnMonsterAction' in z for z in turn[kill+1:])
    assert any('AbstractMonster.die(Z)V' in z for z in java[names[1]]['update()V'])
    hook=next(i for i,z in enumerate(death) if 'AbstractPower.onDeath' in z)
    assert any('ILOAD_1' in z and 'IFEQ' in death[i+1] for i,z in enumerate(death[:hook]))
    cases=[]
    for action in (2,3,4,10,11,30,31,105,170):
        e,s,f=at(candidate,seed,q['actions'][:-1]);v=f.state.vector
        assert v[994]==60 and v[993+BOMB]==1 and v[993+native.POISON]==7
        children=step(s,f,170);r=native.base.ROWS(children.state.vector)
        assert [(x[0],x[1],x[2],x[6]) for x in r[:3]]==[
            (native.base.CHILDREN[0],53,53,1),(native.base.PARENT,0,150,0),(native.base.CHILDREN[1],53,53,1)]
        assert [i for i,b in enumerate(children.supported_actions) if b]==[2,3,4,10,11,30,31,105,170]
        next_f=step(s,children,action);cases.append(dict(action=action,health=next_f.state.vector[0],page=next_f.page))
    write(HERE/'RESULT.json',dict(seed=seed,prefix=len(q['actions']),original=RETAIL,parent_hp_before=60,
                                 poison=7,explosion_count=1,split_hp=[53,53],choices=cases))

if __name__=='__main__':run()
