"""Take every offered card, both wallet rows, the Skip button, and all physical discard rights."""
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from ..after_pickup.verify import choices,check
from ..death_family.verify import to,step
from ..event_results.session import deck,relics
from ..wall.verify import legal
from . import survey,candidate,session

def branch(r):
    def fresh():return to(candidate,r['seed'],r['actions'])
    e,s,f=fresh();check(f);opts=choices(f);v=f.state.vector
    bundle=step(s,f,opts['bundle'][0]);check(bundle)
    cards=[k for k in choices(bundle) if k.startswith('card')]
    assert len(cards)==3+int(session.Q in dict(relics(v)))
    gold=[k for k in opts if k in ('returned','gold')]
    commands=[[],['bundle','back'],*[ [k] for k in opts if k not in ('leave','bundle') ]]
    for c in cards:
        commands.extend([['bundle',c],gold+['bundle',c]])
    if len(gold)==2:commands+=[gold,list(reversed(gold))]
    receipts=[]
    for path in commands:
        e,s,f=fresh();log=[]
        for op in [*path,'leave']:
            before=f.state.vector;aid,row=choices(f)[op]
            nextf=step(s,f,aid);w=nextf.state.vector
            if op.startswith('card'):assert deck(w)==deck(before)+((row[1],row[2]),)
            else:assert deck(w)==deck(before)
            if op in ('returned','gold'):assert w[2]==before[2]+row[1]
            else:assert w[2]==before[2]
            if op.startswith('discard'):assert before[17+aid-105] and w[17+aid-105]==0
            if op=='leave':assert w[6]==5
            else:check(nextf)
            assert before[:2]==w[:2] and relics(before)==relics(w)
            log.append(dict(action=aid,op=op,row=row,page=nextf.page,hp=w[:2],wallet=w[2],belt=w[17:22],cards=w[22]))
            f=nextf
        receipts.append(log)
    return dict(seed=r['seed'],floor=int(v[3]),scene=r['stop']['before']['scene'],native_rows=opts,card_panel=cards,held=relics(v),paths=receipts)
def main():
    with ProcessPoolExecutor(3) as pool:data=list(pool.map(branch,survey.records()))
    write(survey.HERE/'RESULT.json',dict(games=data,source=sha(survey.HERE/'session.py'),rules=sha(survey.HERE/'ORIGINAL.json')))
    print('routes',sum(len(r['paths']) for r in data),'inputs',sum(len(s) for r in data for s in r['paths']))
if __name__=='__main__':main()
