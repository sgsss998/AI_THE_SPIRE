from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...death_family import session as family
from . import candidate as ed
HERE=Path(__file__).resolve().parent

def run():
    q=read(SEARCH/'keys_beyond/continued-after-r110-m112.json');paths=[]
    e,s,f=at(ed,q['seed'],q['actions']);legal=[a for a,b in enumerate(f.supported_actions) if b]
    positions={a//10-1 for a in legal if 10<=a<60}
    assert positions and not 0 in positions and positions<={1,2}
    for a in legal:
        e,s,f=at(ed,q['seed'],q['actions']);w=family.r3.ordinary.observer().inspect(e._source._env)
        assert [m['id'] for m in w['rows']]==['EXPLODER','REPULSOR','SPHERIC_GUARDIAN'] and w['rows'][0]['hp']==0
        g=step(s,f,a);assert g.state.vector[12:15]==(1,1,1)
        paths.append(dict(action=a,initial_health=w['rows'][2]['hp'],next_page=g.page,remaining_hp=g.state.vector[0]))
    d=dump(('monsters.city.SphericGuardian',))['monsters.city.SphericGuardian']
    assert any('BarricadePower' in op for op in d['usePreBattleAction()V']) and any('AbstractMonster.die' in op for op in d['die()V'])
    assert all('SFXAction' in op for op in d['die()V'] if 'NEW ' in op)
    write(HERE/'RESULT.json',dict(seed=q['seed'],prefix=len(q['actions']),retail=RETAIL,actions=paths))
if __name__=='__main__':run()
