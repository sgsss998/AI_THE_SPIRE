from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.sa_calibration_round6.reference import sha,write
from .. import survey
from ..verify import choices
from ...death_family.verify import to,step
from ...event_results.session import deck,relics,CERAMIC
from . import build

HERE=Path(__file__).resolve().parent
FIGHT,HOUSE=6003363635352479919,2626075379317705658
def route(args):
    seed,labels=args
    r=next(row for _,row in survey.cases() if row['seed']==seed)
    e,s,f=to(build,seed,r['actions'])
    first=f.state.vector;raw=e._source._current.choice_metadata['choices']
    assert f.page=='COMBAT_REWARD'
    seen=[]
    for op in labels:
        v=f.state.vector
        options=choices(f)
        assert f.policy_mask==f.supported_actions and not f.action_gaps
        a,x=options[op]
        f=step(s,f,a);w=f.state.vector
        paid=x[1] if op=='gold' else (9 if op.startswith('card') and CERAMIC in dict(relics(v)) else 0)
        assert w[2]-v[2]==paid
        if op.startswith('card'):assert deck(w)==deck(v)+((x[1],x[2]),)
        else:assert deck(w)==deck(v)
        if op=='relic':assert relics(w)==relics(v)+((x[1],0),)
        else:assert relics(w)==relics(v)
        if op=='potion':assert w[17+list(v[17:17+int(v[16])]).index(0)]==x[1]
        if op.startswith('discard'):assert w[17+int(op[-1])]==0
        if op=='leave':assert w[6]==5 and (w[0]==65 and w[4]==2 if seed==HOUSE else w[0]==27 and w[4]==1)
        seen.append(dict(op=op,action=a,physical=x,wallet=w[2],hp=w[:2],act=w[4],page=f.page,items=w[17:22]))
    return dict(seed=seed,prefix=len(r['actions']),before=first[:26],relics=relics(first),
                rows=[(d['kind_name'],d['parameters']) for d in raw],path=seen)
def specs():
    for seed in (FIGHT,HOUSE):
        keys=['gold','potion']+(['relic'] if seed==FIGHT else [])
        cases=[[],['show','back'],['potion','discard0'],*[[k] for k in keys],keys,list(reversed(keys))]
        for label in ('card0','card1','card2'):cases.extend((['show',label],keys+['show',label]))
        for path in cases:yield seed,path+['leave']
def main():
    with ProcessPoolExecutor(3) as p:data=list(p.map(route,specs()))
    write(HERE/'ROUTES.json',dict(code=sha(HERE/'session.py'),routes=data))
    print(len(data),sum(len(r['path']) for r in data))
if __name__=='__main__':main()
