from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ..endgame_search.tournament import HERE as SEARCH,at,read,step,write
from ..reptomancer.session import family
from . import candidate

HERE=Path(__file__).resolve().parent
def run():
    name='relics.MercuryHourglass';op=dump((name,))[name]['atTurnStart()V']
    assert any('DamageAllEnemiesAction' in z for z in op) and any(z.endswith('ICONST_3') for z in op) and any('DamageType.THORNS' in z for z in op)
    seen=[]
    q=read(SEARCH/'health/champ-map-left34.json')
    e,s,f=at(candidate,q['seed'],q['actions'][:-1]);before=family.r3.ordinary.rows(f.state.vector)
    assert [z[1] for z in before[:3]]==[29,0,2] and before[0][family.STATUS['POISON']]==6
    f=step(s,f,170);legal=[i for i,b in enumerate(f.supported_actions) if b]
    assert [z[1] for z in family.r3.ordinary.rows(f.state.vector)[:3]]==[20,0,0] and len(legal)==5
    assert all(a//10==1 for a in legal if 10<=a<60)
    for a in legal:
        e,s,f=at(candidate,q['seed'],q['actions']);g=step(s,f,a)
        assert g.state.vector[12:15]==(1,1,1)
        seen.append(dict(action=a,page=g.page,remaining_health=g.state.vector[0]))
    write(HERE/'RESULT.json',dict(retail=RETAIL,seed=q['seed'],prefix=len(q['actions']),pre=(29,0,2),post=(20,0,0),legal=legal,branches=seen))
if __name__=='__main__':run()
