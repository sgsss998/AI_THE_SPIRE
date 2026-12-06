from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...episode import option_row
from ...event_results.session import deck,relics
from . import candidate as ed
HERE=Path(__file__).resolve().parent
def run_branch(case):
    prefix,order=case;q=read(SEARCH/'early_keys/three-keys-act-three.json');e,s,f=at(ed,q['seed'],q['actions'][:prefix]);initial=f
    def item(k):return next(a for a,b in enumerate(f.supported_actions) if b and (r:=option_row(f.state.vector,a)) and r[0]==k)
    take=[]
    for operation in order:
        v=f.state.vector
        if operation in ('gold','potion'):
            a=item(4 if operation=='gold' else 3);f=step(s,f,a)
            assert f.state.vector[:26]==v[:26] and deck(f.state.vector)==deck(v)
            assert not any(option_row(f.state.vector,j)[0]==(4 if operation=='gold' else 3) for j in range(110,165) if f.supported_actions[j])
        elif operation=='leave':
            f=step(s,f,171);assert f.state.vector[6]==5
        else:
            f=step(s,f,item(15));a=110+int(operation);r=option_row(f.state.vector,a);f=step(s,f,a)
            assert deck(f.state.vector)==deck(v)+((r[1],r[2]),)
        assert f.state.vector[2]==16 and f.state.vector[12:15]==(1,1,1) and relics(v)==relics(f.state.vector)
        take.append(dict(command=operation,wallet=f.state.vector[2],count=len(deck(f.state.vector)),belt=f.state.vector[17:22],page=f.page))
    return dict(step=prefix,floor=initial.state.vector[3],operations=take)
def run():
    methods=dump(('characters.AbstractPlayer','rewards.RewardItem'))
    assert any(x.endswith(' Ectoplasm') for x in methods['characters.AbstractPlayer']['gainGold(I)V'])
    assert any('Sozu' in x for x in methods['rewards.RewardItem']['claimReward()Z'])
    cases=[(523,('leave',)),(523,('gold','0','leave')),(523,('1','gold','leave')),
           (561,('potion','2','gold','leave')),(561,('gold','potion','0','leave'))]
    with ProcessPoolExecutor(2) as p:rows=list(p.map(run_branch,cases))
    write(HERE/'RESULT.json',dict(seed=7311000000000000021,jar=RETAIL,routes=rows))
if __name__=='__main__':run()
