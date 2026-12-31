from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from ..death_family.verify import to,step
from ..event_results.session import relics,deck
from ..wall.verify import legal
from . import survey,fixed,session

def choices(f):
    want={};v=f.state.vector
    for a in legal(f):
        if 110<=a<170:
            x=v[322+6*(a-110):328+6*(a-110)];k=x[0]
            label={1:f'card{a-110}',2:'relic',3:'potion',4:'returned' if x[2] else 'gold',5:'key',15:'show'}[k]
        else:x=None;label='leave' if a==171 else 'back' if a==177 else f'discard{a-105}'
        want[label]=(a,x)
    return want

def run(entry):
    file,r=entry
    def fresh():return to(fixed,r['seed'],r['actions'])
    e,s,f=fresh();v=f.state.vector;init=choices(f)
    if f.page!='COMBAT_REWARD' or f.action_gaps:return dict(seed=r['seed'],file=file,blocked=f.page,gaps=f.action_gaps)
    paths=[[],*[ [k] for k in init if k not in ('show','leave') ]];rs=init.get('relic',(None,None))[1]
    if 'show' in init:
        card=step(s,f,init['show'][0])
        paths += [['show','back']]
        for label in choices(card):
            if not label.startswith('card'):continue
            paths.extend([['show',label],[*[k for k in ('returned','gold','potion','relic') if k in init],'show',label]])
    if 'gold' in init and 'relic' in init:paths.extend([['relic','gold'],['gold','relic']])
    if 'returned' in init:paths.extend([['gold','returned'],['returned','gold']])
    logs=[]
    for path in paths:
        e,s,f=fresh();seq=[]
        for op in [*path,'leave']:
            b=f.state.vector;a,x=choices(f)[op];f=step(s,f,a);w=f.state.vector
            delta=0
            if op in ('gold','returned') and session.later.combat.ECTO not in dict(relics(b)):delta=x[1]
            if op=='relic' and x[1]==session.access.COIN:delta=300
            assert w[2]-b[2]==delta
            if op=='relic':
                count=0 if x[1]==session.access.COIN else session.counter[int(x[1])]
                assert relics(w)==relics(b)+((x[1],count),)
            else:assert relics(w)==relics(b)
            if op=='key':assert w[14]==1 and 'relic' not in choices(f)
            if op.startswith('card'):assert deck(w)==deck(b)+((x[1],x[2]),)
            else:assert deck(w)==deck(b)
            if op=='potion':
                target=next((i for i in range(int(b[16])) if not b[17+i]),None)
                if target is not None:assert w[17+target]==x[1]
            if op=='leave':assert w[6]==5
            else:assert not f.action_gaps and f.supported_actions==f.policy_mask
            seq.append(dict(op=op,action=a,physical=x,page=f.page,hp=w[:2],wallet=w[2],relics=relics(w),belt=w[17:22],deck_size=w[22]))
        logs.append(seq)
    return dict(seed=r['seed'],file=file,floor=v[3],prefix=len(r['actions']),initial=init,paths=logs)
def main():
    cases=[t for t in survey.cases() if t[0] in ('shard-0000.jsonl.gz','shard-0001.jsonl.gz')]
    with ProcessPoolExecutor(3) as pool:data=list(pool.map(run,cases))
    write(survey.HERE/'FIRST200.json',dict(source=sha(survey.HERE/'session.py'),rules=sha(survey.HERE/'RULES.json'),cases=data))
    print('cases',len(data),'routes',sum(len(r.get('paths',[])) for r in data),'actions',sum(len(b) for r in data for b in r.get('paths',[])))
if __name__=='__main__':main()
