from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..gremlin_leader.original import execute
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from . import candidate as ed
HERE=Path(__file__).resolve().parent

def run():
    original=execute(HERE/'RetailTimer.java','RetailTimer',('monsters.beyond.Exploder','powers.ThornsPower'))
    assert 'SHAPES\t' in original
    data=dump(('powers.ExplosivePower','actions.unique.PoisonLoseHpAction'))
    explosive='\n'.join(data['powers.ExplosivePower']['duringTurn()V'])
    assert 'SuicideAction' in explosive and 'BIPUSH 30' in explosive and 'DamageType.THORNS' in explosive
    assert any('DamageType.HP_LOSS' in s for s in data['actions.unique.PoisonLoseHpAction']['update()V'])
    q=read(SEARCH/'early_keys/all-keys-boss-win-20.json');examples=[]
    for a in (21,23,170):
        e,s,f=at(ed,q['seed'],q['actions']);v=f.state.vector
        assert [i for i,b in enumerate(f.supported_actions) if b]==[21,23,170] and v[12:15]==(1,1,1)
        assert [v[i+1] for i in (993,1045,1097)]==[0,7,0]
        g=step(s,f,a);examples.append(dict(action=a,before=f.page,after=g.page,hp=g.state.vector[0],keys=g.state.vector[12:15]))
    write(HERE/'RESULT.json',dict(source=q['seed'],prefix=len(q['actions']),jar=RETAIL,original_rules=original.strip(),public_branches=examples))
if __name__=='__main__':run()
