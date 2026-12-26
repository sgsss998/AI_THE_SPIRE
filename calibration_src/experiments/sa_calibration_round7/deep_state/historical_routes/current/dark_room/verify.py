"""Replay each natural final blow and check the resulting cash, card, and map transactions."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ....endgame_search.tournament import at,step,read,write
from ....regrow import original as regrow
from . import candidate,session
HERE=Path(__file__).resolve().parent
def one(task):
    pattern,choice=task
    src,=HERE.parent.glob(pattern);row=read(src);e,s,f=at(candidate,row['seed'],row['actions'])
    goods=e._inner.delegate._reward;assert isinstance(goods,session.copper.Stock) and f.policy_mask==f.supported_actions
    wallet=f.state.vector[2];deck=session.last.room.game.deck(f.state.vector);before=f.state.vector
    def take(kind,index=0):
        nonlocal f,goods
        action=[a for a,(k,j) in goods.choices.items() if k==kind][index]
        f=step(s,f,action)
        return action
    path=[]
    if choice is not None:
        path.append(take('gold'));assert f.state.vector[2]==wallet+25
        path.append(take('open'));v=f.state.vector;j=322+choice*6
        face=v[j+1:j+3];path.append(take('card',choice));assert session.last.room.game.deck(f.state.vector)==deck+(face,)
    path.append(take('proceed'));v=f.state.vector
    assert v[6]==5 and v[0:2]==before[:2] and v[12:15]==before[12:15] and v[2]==wallet+(0 if choice is None else 25)
    return dict(source=src.name,policy_inputs=len(row['actions']),choice=choice,path=path,purse=v[2],keys=v[12:15],deck_size=v[22])
def run():
    cases=[(s,c) for s in ('*-807-resume-boss-relic.json','*-798-resume-boss-relic.json') for c in (None,0,1,2)]
    with ProcessPoolExecutor(2) as workers:records=list(workers.map(one,cases))
    tables=dump(('powers.ThousandCutsPower','cards.tempCards.Shiv','monsters.beyond.Darkling'))
    methods={}
    for name,head,need in [('powers.ThousandCutsPower','onAfterCardPlayed(',('DamageAllEnemiesAction','amount')),
       ('cards.tempCards.Shiv','use(',('DamageAction',)),('monsters.beyond.Darkling','damage(',('halfDead','die'))]:
        k,lines=next((k,v) for k,v in tables[name].items() if k.startswith(head));assert all(any(s in l for l in lines) for s in need)
        methods[name+'.'+k]=sha256('\n'.join(lines).encode()).hexdigest()
    write(HERE/'RESULT.json',dict(original=RETAIL,methods=methods,original_regrow=read(HERE.parents[2]/'regrow/RETAIL.json'),
        cases=records,session_hash=sha256((HERE/'session.py').read_bytes()).hexdigest()))
if __name__=='__main__':run()
