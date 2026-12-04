"""Try different published choices in Act II. Only replayable complete routes enter the deepest ledger."""
from argparse import ArgumentParser
from collections import Counter
from importlib import import_module
from pathlib import Path
from heapq import heappush,heappop
from time import monotonic
from random import Random
from .run import HERE,follow,read,replay,write
def explore(edition,maximum,width):
    t=monotonic();root=HERE/'run-54072728-0--24-11.json';seed=54072728
    base=read(root)['actions'];paths=[];queue=[];seen=set();rng=Random(7935);count=0
    def submit(prefix,priority):
        h=bytes(prefix)
        if h in seen:return
        seen.add(h);heappush(queue,(-priority,rng.random(),h))
    submit(base,0)
    best=0
    for i in range(maximum):
        if not queue:break
        _,_,prefix=heappop(queue)
        r=follow(seed,-width,0,cap=1350,flavor=34,edition=edition,explicit_actions=list(prefix))
        s=r['end'];actions=r['actions']
        paths.append(dict(index=i,steps=len(actions),public_ending=s['scene'],floor=r['peak'],hp=s['hp'],reason=r['reason'],trace=r['trace']))
        if r['peak']>best:
            best=r['peak'];r['independent_replay']=replay(r);write(HERE/('deepest-'+str(best)+'.json'),r)
            print('best',i,best,s['scene'],s['hp'],len(actions),flush=True)
        for row in r['milestones']:
            if 'action' not in row or row['act']<2:continue
            screen=row['screen'];floor=row['floor']
            if screen not in (1,5,7,8,10):continue
            for a in row['legal']:
                if a==row['action'] or a<110 or a>=180:continue
                bias={5:11,7:4,1:3,10:-3,8:-6}[screen]
                submit(actions[:row['step']]+[a],floor+bias+.6*rng.random())
        if i%8==0:print('attempts',i+1,'queue',len(queue),flush=True)
        if best>=35:break
    write(HERE/'PATH_SEARCH.json',dict(edition=edition.__name__,root=root.name,
          beam_width=width,games=len(paths),seconds=round(monotonic()-t,2),peak=best,paths=paths))
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('edition');p.add_argument('--limit',type=int,default=35);p.add_argument('--width',type=int,default=26)
    a=p.parse_args();explore(import_module(a.edition),a.limit,a.width)
