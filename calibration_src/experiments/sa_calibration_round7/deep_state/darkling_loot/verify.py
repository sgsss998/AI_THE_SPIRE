from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...event_results.session import deck,relics
from ...episode import option_row
from . import candidate as ed,session
HERE=Path(__file__).resolve().parent
def check(case):
    file,pick=case;q=read(SEARCH/'keys_beyond'/f'{file}.json');e,s,base=at(ed,q['seed'],q['actions'][:-1])
    vv=base.state.vector
    assert base.page=='DELEGATED' and vv[12:15]==(1,1,1)
    w=session.family.r3.ordinary.observer().inspect(e._source._env)
    assert sum(1 for m in w['rows'] if m['half_dead'])==2 and sum(1 for m in w['rows'] if m['targetable'])==1
    f=step(s,base,q['actions'][-1]);assert f.page=='COMBAT_REWARD'
    before=f.state.vector
    if pick is not None:
        f=step(s,f,110);assert f.state.vector[2]==before[2]
        f=step(s,f,110);r=option_row(f.state.vector,110+pick);f=step(s,f,110+pick);assert deck(f.state.vector)==deck(before)+((r[1],r[2]),)
    g=step(s,f,171);assert g.state.vector[6]==5 and g.state.vector[12:15]==(1,1,1) and relics(g.state.vector)==relics(before)
    return dict(route=file,pick=pick,wallet=g.state.vector[2],keys=g.state.vector[12:15],hp=g.state.vector[0])
def run():
    c='monsters.beyond.Darkling';body=dump((c,))[c]['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V']
    assert any('AbstractMonster.die()V' in op for op in body) and any('MonsterGroup.monsters' in op for op in body)
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(check,[('after-r110-m111',None),('after-r110-m111',0),('after-r110-m112',1),('after-r110-m112',2)]))
    write(HERE/'RESULT.json',dict(retail=RETAIL,defeated_group='two recovering and one last living Darkling',settlements=out))
if __name__=='__main__':run()
