"""Replay each of the three original branches; keep all physical inputs to its natural ending."""
from collections import Counter
from random import Random
from ...episode import select
from . import sample,candidate

def run(branch):
    e,s,f,initial=sample.at(candidate);prefix=initial[:]
    rng=Random(sample.SEED);visits=Counter()
    for n in range(800):
        if f.done or not any(f.supported_actions):break
        aid=110+branch if n==0 else select(f,sample.keys(f),rng,'survival',visits)
        prefix.append(dict(aid=aid,prior=sample.compact(e,f)));f=sample.step(s,f,aid)
    return dict(branch=branch,seed=sample.SEED,inputs=prefix,endpoint=sample.compact(e,f),terminal=f.done)
if __name__=='__main__':
    for j in range(3):
        result=run(j);sample.write(sample.HERE/f'PLAN_{j}.json',result);print(j,len(result['inputs']),result['terminal'],result['endpoint']['page'],result['endpoint']['floor'],flush=True)
