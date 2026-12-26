from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL
from ...event_results.session import deck
from ...episode import option_row
from ..endgame_search.tournament import HERE as SEARCH, read, write, at, step
from . import candidate
from .session import last

HERE=Path(__file__).resolve().parent

def run():
    q=read(SEARCH/'health/moai-from-36.json')
    assert q['end']['page']=='REWARD_UNVERIFIED' and q['actions'][-1]==170
    name='monsters.beyond.Darkling'
    original=dump((name,))[name]['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V']
    assert any('AbstractMonster.halfDead' in line for line in original) and any('AbstractMonster.die()V' in line for line in original)
    paths=[]
    for choice in (None,0,1,2):
        e,s,f=at(candidate,q['seed'],q['actions'][:-1]);v=f.state.vector
        assert [(r[1],r[last.family.STATUS['POISON']],r[5]) for r in last.family.r3.ordinary.rows(v)[:3]]==[(2,2,0),(0,0,1),(3,8,0)]
        rewards=step(s,f,170);assert rewards.page=='COMBAT_REWARD'
        f=rewards
        if choice is not None:
            f=step(s,f,110);assert f.state.vector[2]==v[2]
            f=step(s,f,110);item=option_row(f.state.vector,110+choice)
            f=step(s,f,110+choice);assert deck(f.state.vector)==deck(v)+((item[1],item[2]),)
        g=step(s,f,171);assert g.state.vector[0:2]==(19,30) and g.state.vector[6]==5 and g.state.vector[12:15]==(1,1,1)
        paths.append(dict(choice=choice,hp=g.state.vector[0],gold=g.state.vector[2]))
    write(HERE/'RESULT.json',dict(seed=q['seed'],prefix=len(q['actions']),original=RETAIL,branches=paths))

if __name__=='__main__':run()
