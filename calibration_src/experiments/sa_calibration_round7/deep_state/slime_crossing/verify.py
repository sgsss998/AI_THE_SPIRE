from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from . import candidate
from .session import dc

HERE=Path(__file__).resolve().parent

def run():
    q=read(SEARCH/'health/after-poison-split-7311000000000000055.json')
    assert q['actions'][-1]==170 and not q['end']['legal']
    name='monsters.exordium.SpikeSlime_L'
    java=dump((name,))[name]
    damage=java['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V']
    assert any('currentHealth' in x for x in damage) and any('setMove' in x for x in damage)
    assert any('SuicideAction' in x for x in java['takeTurn()V'])
    paths=[]
    for action in (11,31,51):
        e,s,f=at(candidate,q['seed'],q['actions'][:-1]);p=dc.HOUSE.ROWS(f.state.vector)
        assert p[0][1:3]==(29,53) and p[0][dc.base.POISON]==8
        f=step(s,f,170);v=f.state.vector;rows=dc.HOUSE.ROWS(v)
        assert [r[0] for r in rows]==[dc.MEDIUM[0],dc.LARGE[0],dc.MEDIUM[0],dc.HOUSE.PARENT,dc.LARGE[1]]
        hp=[r[1] for r in rows];assert hp==[21,0,21,0,50] and v[1770]==5
        legal=[a for a,b in enumerate(f.supported_actions) if b]
        assert {a//10-1 for a in legal if 10<=a<60}=={0,2,4}
        assert e._source._backend.CARD_IDS[int(v[1253+6])-1]=='Eviscerate'
        g=step(s,f,action);after=[r[1] for r in dc.HOUSE.ROWS(g.state.vector)];hp[action//10-1]-=15
        assert after==hp
        paths.append(dict(action=action,actual_physical_slot=action//10-1,hp=after))
    write(HERE/'RESULT.json',dict(original=RETAIL,seed=q['seed'],prefix=len(q['actions']),mask=legal,targets=paths))

if __name__=='__main__':run()
