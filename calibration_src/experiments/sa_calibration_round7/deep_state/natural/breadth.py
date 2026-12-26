"""Probe a variety of A20 seeds already seen near the first boss, from a full normal reset."""
from collections import Counter
from random import Random
from time import monotonic
import gzip,json
from .run import HERE,R7,follow,replay,write,read
from . import noncombat
from ..fungal_parasite import signed
from ...episode import select
from ...grids.verify import step

def learn(seed,strategy):
    e=signed.make_engine();s=signed.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
    visits=Counter();rng=Random(seed+8384);rows=[];line=[];cuts={}
    for i in range(1300):
        v=f.state.vector;floor=int(v[3]);screen=int(v[6]);cuts.setdefault(floor,i)
        legal=[a for a,b in enumerate(f.supported_actions) if b]
        if f.done or not legal:break
        a=select(f,legal,rng,strategy,visits);line.append(a)
        if screen in noncombat.PAGE:rows.append(dict(floor=floor,screen=noncombat.PAGE[screen],aid=a))
        f=step(s,f,a)
    return dict(seed=seed,receipts=rows),line,cuts

def run():
    started=monotonic();picked={}
    for dirname in ('discovery-replay-v19','replay-pilot-v14','discovery-300-v17','discovery-r6'):
        for file in (R7/'runs'/dirname).glob('*gz'):
            for l in gzip.open(file,'rt'):
                r=json.loads(l);seed=r['seed']
                if r['engine_floor']>=13 and seed not in picked:picked[seed]=(r['engine_floor'],r['strategy'])
    out=[];best=0
    for seed,(prior,strat) in sorted(picked.items(),key=lambda i:(-i[1][0],i[0])):
        archive,line,cuts=learn(seed,strat)
        for start in (min(14,max(cuts)),8,0):
            inputs=line[:cuts.get(start,0)]
            r=follow(seed,-28,0,cap=1400,flavor=34,edition=signed,explicit_actions=inputs,opening_record=archive)
            print(seed,start,r['peak'],len(r['actions']),r['end']['hp'],r['reason'],r['end']['page'],flush=True)
            out.append(dict(seed=seed,original=prior,previous_strategy=strat,start=start,peak=r['peak'],inputs=len(r['actions']),
                            reason=r['reason'],hp=r['end']['hp'],scene=r['end']['scene'],trace=r['trace']))
            if r['peak']>=16:
                r['independent_replay']=replay(r);write(HERE/(f'city-start-{seed}-{start}.json'),r)
            best=max(best,r['peak'])
        write(HERE/'BREADTH.json',dict(edition=signed.__name__,seconds=round(monotonic()-started,2),highest=best,runs=out))
        if best>=35:break
if __name__=='__main__':run()
