from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
from experiments.sa_calibration_round6.reference import sha,write
from ...event_results.session import deck,relics
from ...death_family.verify import to,step
from ...wall.verify import legal
from .. import survey as older
from . import survey,build,session,chests
HERE=Path(__file__).resolve().parent
V39='discovery-late-10000-v39'
V36='discovery-strong-1000-v36'

def menu(f):
    out={}
    for a in legal(f):
        if a==171:label='leave'
        elif a==177:label='back'
        elif a in range(105,110):label='discard'+str(a-105)
        elif a in range(70,75):label='drink'+str(a-70)
        elif 110<=a<170:
            x=f.state.vector[322+6*(a-110):328+6*(a-110)]
            label={1:f'card{a-110}',2:f'relic{int(x[1])}',3:'potion',4:'returned' if x[2] else 'gold',5:'key',15:f'show{int(x[3])}'}[x[0]]
        else:raise AssertionError((f.page,a))
        out[label]=a
    return out

def selected(f,pick):
    keys=list(menu(f))
    choose=lambda prefix:[k for k in keys if k.startswith(prefix)]
    if pick=='first':return next(iter(choose('relic')),None)
    if pick=='last':return next(iter(reversed(choose('relic'))),None)
    return pick if pick in keys else None

def route(task):
    family,r,variant=task;seed=r['seed']
    e,s,f=to(build,seed,r['actions'])
    if f.page!='COMBAT_REWARD' or f.action_gaps:return dict(batch=family,seed=seed,variant=variant,prefix=len(r['actions']),open=False,page=f.page,legal=legal(f),gaps=f.action_gaps)
    first=f.state.vector;start=menu(f);seq=[]
    def act(label):
        nonlocal f
        b=f.state.vector;a=menu(f)[label];x=b[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else ()
        assert f.policy_mask==f.supported_actions and not f.action_gaps
        f=step(s,f,a);w=f.state.vector
        if label=='gold' or label=='returned':
            assert w[2]==b[2]+(0 if session.ECTO in dict(relics(b)) else x[1])
        if label.startswith('card'):assert deck(w)==deck(b)+((x[1],x[2]),)
        if label.startswith('relic'):assert x[1] in dict(relics(w)) and x[1] not in dict(relics(b))
        if label=='key':assert w[14]==1 and w[22]==b[22] and relics(w)==relics(b)
        if label=='potion' and 0 in b[17:17+int(b[16])]:
            assert w[17+list(b[17:17+int(b[16])]).index(0)]==x[1]
        if label=='leave':assert (w[6] in (3,6) and w[8]==8 and w[3]==b[3]+1) if b[8]==7 else w[6]==5
        seq.append(dict(option=label,action=a,physical=x,available=legal(f),hp=w[:2],gold=w[2],belt=w[17:22],deck_size=w[22],keys=w[12:15],page=f.page))
    if variant!='skip':
        order=['gold','returned','first','last','potion'] if variant in ('first','last') else ['returned','key','last','gold','potion']
        for pick in order:
            label=selected(f,pick)
            if label:act(label)
        while any(k.startswith('show') for k in menu(f)):
            groups=[k for k in menu(f) if k.startswith('show')]
            group=groups[-1 if variant=='reverse' else 0]
            act(group);act('back');act(group)
            options=[k for k in menu(f) if k.startswith('card')]
            n=0 if variant=='first' else -1 if variant=='last' else min(1,len(options)-1)
            act(options[n])
    act('leave')
    assert f.state.vector[0]>0
    return dict(batch=family,seed=seed,variant=variant,prefix=len(r['actions']),open=True,initial=start,rows=first[322:322+6*(len(start)+3)],steps=seq)

def cases():
    return [(V39,r) for fn,r in survey.cases() if fn[6:10] in ('0000','0001','0002')]+[(V36,r) for fn,r in older.cases() if fn[6:10] in ('0003','0004','0005')]
def main():
    tasks=[(f,r,name) for f,r in cases() for name in ('skip','first','last','reverse')]
    with ProcessPoolExecutor(3) as pool:rs=list(pool.map(route,tasks))
    write(HERE/'ROUTES.json',dict(encounter=sha(HERE/'session.py'),treasure=sha(HERE/'chests.py'),routes=rs))
    print(Counter((r['batch'],r['open']) for r in rs),sum(len(r.get('steps',[])) for r in rs))
if __name__=='__main__':main()
