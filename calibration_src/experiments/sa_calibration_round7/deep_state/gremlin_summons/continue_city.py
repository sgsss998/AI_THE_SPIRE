from pathlib import Path
from ..natural.run import read,write,follow,replay
from ..gremlin_leader.verify import at,step
from ...episode import option_row,CARD
from . import candidate
HERE=Path(__file__).resolve().parent
def go():
    source=read(HERE/'NATURAL.json');seed=source['seed']
    variants=[]
    for i in (484,485,486,489):
        e,s,f=at(candidate,seed,source['actions'][:i]);available=[a for a,b in enumerate(f.supported_actions) if b and a>=110]
        print(i,'acts',[(a,option_row(f.state.vector,a)) for a in available],flush=True)
        for a in available:
            if a!=source['actions'][i] and (i==489 or a==171):variants.append((i,a))
    best=0
    for i,a in variants:
        r=follow(seed,-55,0,flavor=34,edition=candidate,explicit_actions=source['actions'][:i]+[a])
        r['independent_replay']=replay(r)
        write(HERE/(f'city{i}-{a}.json'),r)
        print(i,a,r['peak'],r['end']['hp'],r['end']['scene'],r['reason'],len(r['actions']),flush=True)
        if r['peak']>best:best=r['peak'];write(HERE/'DEEPEST.json',r)
if __name__=='__main__':go()
