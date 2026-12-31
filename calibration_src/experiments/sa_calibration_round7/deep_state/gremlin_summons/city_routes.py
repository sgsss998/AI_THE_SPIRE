from collections import Counter
from pathlib import Path
from heapq import heappush,heappop
from random import Random
from time import monotonic
from ..natural.run import follow,read,write,replay
from . import candidate
HERE=Path(__file__).resolve().parent
def go(source_name="city484-171.json",tag="",edition=candidate,limit=45):
    source=read(HERE/source_name);seed=source['seed'];seen=set();queue=[];rng=Random(seed);best=0;besthp=-1;results=[];start=monotonic()
    def add(line,priority):
        line=bytes(line)
        if line in seen:return
        seen.add(line);heappush(queue,(-priority,rng.random(),line))
    add(source['actions'][:-1]+[171],100)
    for i in range(int(limit)):
        if not queue:break
        _,_,line=heappop(queue);r=follow(seed,-52,0,flavor=34,edition=edition,explicit_actions=list(line))
        f=r['end'];print(i,r['peak'],f['hp'],f['scene'],r['reason'],len(r['actions']),flush=True)
        results.append(dict(i=i,peak=r['peak'],hp=f['hp'],reason=r['reason'],scene=f['scene'],steps=len(r['actions']),trace=r['trace']))
        if r['peak']>best or r['peak']==best and f['hp']>besthp:
            best=r['peak'];besthp=f['hp'];r['independent_replay']=replay(r);write(HERE/(f'{tag}floor{best}.json'),r)
        for m in r['milestones']:
            if 'action' not in m or m['floor']<25:continue
            for a in m['legal']:
                if a==m['action'] or not 110<=a<=177:continue
                order={5:14,6:15,7:5,1:16,10:4,8:6,2:2}.get(m['screen'])
                if order:add(r['actions'][:m['step']]+[a],m['floor']+order+.15*m['hp']+rng.random())
        write(HERE/(tag+'CITY_SEARCH.json'),dict(seed=seed,peak=best,seconds=round(monotonic()-start,2),attempts=results))
        if best>=35:break
if __name__=='__main__':
    import sys
    from importlib import import_module
    args=sys.argv[1:];go(*args[:2],*([import_module(args[2]),*args[3:]] if len(args)>2 else []))
