"""Search full-start public action prefixes; combat lookahead only changes the chosen legal action."""
from collections import Counter
from heapq import heappop,heappush
from random import Random
from time import monotonic
from pathlib import Path
from .run import HERE,follow,replay,read,write
from ..gremlin_leader import exploration as edition

def search(seed,limit,width):
    started=monotonic();queue=[];known=set();results=[];best=0;seen_floor={};rng=Random(seed)
    def add(line,priority):
        key=bytes(line)
        if key in known:return
        known.add(key);heappush(queue,(-priority,rng.random(),key))
    if seed==54072728:
        for file in ('run-54072728-0--24-11.json','run-54072728-0--30-10.json','run-54072728-16--40-0.json'):
            add(read(HERE/file)['actions'],110)
        from ..gremlin_leader.verify import route
        for file in ('deepest-24.json','candidate-second-50-12.json','depth-31.json'):
            src,line,end=route(file);add(line,115)
            for m in src['milestones']:
                if m.get('screen')==5 and m['act']==2:
                    ix=m['step']+1;add(line[:ix],105)
    else:
        # Take a verified ordinary opening and let the signed rules handle Slime Boss.
        for p in sorted(HERE.glob('run-'+str(seed)+'-*.json')):
            r=read(p)
            if r['peak']==16 and r['end']['hp']>0:add(r['actions'],24)
    for attempt in range(limit):
        if not queue:break
        _,_,prefix=heappop(queue)
        r=follow(seed,-width,0,cap=1800,flavor=34,edition=edition,explicit_actions=list(prefix))
        end=r['end'];floor=r['peak']
        print(attempt,floor,end['hp'],r['reason'],end['page'],len(prefix),len(r['actions']),flush=True)
        results.append(dict(attempt=attempt,peak=floor,hp=end['hp'],scene=end['scene'],steps=len(r['actions']),reason=r['reason'],trace=r['trace']))
        if floor>best or (floor==best and end['hp']>seen_floor.get(floor,-1)):
            best=floor;seen_floor[best]=end['hp'];r['independent_replay']=replay(r)
            write(HERE/('act2-'+str(seed)+'-floor-'+str(floor)+'.json'),r)
        for row in r['milestones']:
            if 'action' not in row or row['floor']<16:continue
            p=row['page'];screen=row['screen'];hp=row['hp'];floor=row['floor'];step=row['step']
            # At act transition deliberately try opening every chest and each relic.
            if p=='BOSS_CHEST_ROOM' and row['action']!=110 and not any(q['page']=='BOSS_RELIC_PICKER' for q in r['milestones'] if q['step']<step):
                add(r['actions'][:step]+[110],85);continue
            for a in row['legal']:
                if a==row['action'] or not 110<=a<=177:continue
                if p=='BOSS_RELIC_PICKER' and a in (110,111,112):value=45
                elif p=='BOSS_RELIC_PICKER':continue
                elif p=='BOSS_CHEST_ROOM':continue
                elif 'ASTROLABE' in p:value=18
                elif screen==5:value=17+floor
                elif screen==1:value=14+floor
                elif screen==7:value=14+floor
                elif screen==10:value=8+floor
                elif screen==8:value=6+floor
                else:continue
                # Keep exploring earlier branches with high remaining HP as well as the deepest branch.
                add(r['actions'][:step]+[a],value+hp*.24+rng.uniform(0,7))
        if attempt%10==0 or not queue:
            write(HERE/('act2-search-'+str(seed)+'.json'),dict(edition=edition.__name__,seed=seed,
                    attempts=len(results),seconds=round(monotonic()-started,2),best=best,results=results))
        if best>=35:break
    write(HERE/('act2-search-'+str(seed)+'.json'),dict(edition=edition.__name__,seed=seed,
          attempts=len(results),seconds=round(monotonic()-started,2),best=best,results=results))
if __name__=='__main__':
    import sys
    search(*map(int,sys.argv[1:4]))
