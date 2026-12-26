from pathlib import Path
from ..death_causes import cohort
from ... import returned_relics_and_panache_targets as base
from ..following_combat.capture import replay,step
from ...wall.verify import legal
from ... import campaign
HERE=Path(__file__).parent

def inputs():
    c=campaign.read(cohort.HERE/'cases/8049.json');r=campaign.read(cohort.HERE/'verified/routes/8049.json')
    return c['job'],r['inputs']
def summary(raw):
    base=raw.base
    return dict(step=raw.step_count,head=base[:32],relics=[base[j:j+2] for j in range(32,112,2) if base[j]],
                deck=[base[j:j+2] for j in range(706,898,2) if base[j]],raw_rows=base[322:322+6*12])
def run():
    job,actions=inputs();e,s,f=replay(base,job,actions);owner=e._inner.delegate._reward
    print(len(actions),f.page,legal(f),type(owner),owner.choices,flush=True)
    before=owner.p;rows=[]
    for aid,(op,j) in owner.choices.items():
        if op!='proceed':continue
        raw=81+j;env=e._source._env.clone();assert env.is_valid(raw) and env.step(raw)
        alt=tuple(env.observe())
        print('before',before.base[:32],'after',alt[:32],flush=True)
        delta=[(i,a,b) for i,(a,b) in enumerate(zip(before.base,alt)) if a!=b and (i<112 or 706<=i<898)];print('delta',delta,flush=True)
        rows.append(dict(public=aid,physical=raw,after=tuple(map(int,alt[:32])),changes=[(i,int(a),int(b)) for i,a,b in delta]))
    campaign.write(HERE/'REPRO.json',dict(seed=job['seed'],job=job,inputs=actions,public=legal(f),owner=type(owner).__name__,before=summary(before),leave=rows))
if __name__=='__main__':run()
