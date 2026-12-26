from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...event_results.session import deck,relics
from ...episode import option_row
from . import candidate
from .session import last

HERE=Path(__file__).resolve().parent

def run():
    record=read(SEARCH/'health/r110-m112-42.json')
    assert record['end']['page']=='REWARD_UNVERIFIED' and record['actions'][-1]==170
    classes=('monsters.beyond.Darkling','powers.PoisonPower','actions.unique.PoisonLoseHpAction')
    original=dump(classes)
    damage=original[classes[0]]['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V']
    assert any('AbstractMonster.die()V' in line for line in damage)
    assert any('PoisonLoseHpAction' in line for lines in original[classes[1]].values() for line in lines)
    assert any('damage(' in line for line in original[classes[2]]['update()V'])
    cases=[]
    for pick in (None,0,1,2):
        e,s,before=at(candidate,record['seed'],record['actions'][:-1])
        rows=last.family.r3.ordinary.rows(before.state.vector)
        assert [(r[1],r[last.family.STATUS['POISON']]) for r in rows[:3]]==[(2,7),(3,5),(4,4)]
        f=step(s,before,170)
        assert f.page=='COMBAT_REWARD' and f.state.vector[0]==14 and f.state.vector[12:15]==(1,1,1)
        v=f.state.vector
        if pick is not None:
            f=step(s,f,110)
            assert f.state.vector[2]==v[2]
            choice=step(s,f,110);r=option_row(choice.state.vector,110+pick)
            f=step(s,choice,110+pick)
            assert deck(f.state.vector)==deck(v)+((r[1],r[2]),)
        g=step(s,f,171)
        assert g.state.vector[6]==5 and g.state.vector[12:15]==v[12:15] and relics(v)==relics(g.state.vector)
        cases.append(dict(pick=pick,wallet=g.state.vector[2],keys=g.state.vector[12:15],hp=g.state.vector[0]))
    write(HERE/'RESULT.json',dict(original_jar=RETAIL,seed=record['seed'],prefix=len(record['actions']),cases=cases))

if __name__=='__main__':run()
