from pathlib import Path
import gzip,json
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,read,sha
from experiments.wing_removal_640.session import current_deck
from experiments.action193_grid.session import witness
from ... import split_ending,timed_offers
from ...grids.verify import step
from ...shop_range.followup.effects import reader
from ...shop_range.audit import REL
HERE=Path(__file__).resolve().parent
SEEDS={5702769676937339510,7772465238672328358}
def originals():
    wanted=set(SEEDS)
    for f in sorted((HERE.parents[1]/'runs/discovery-mix-10000-v57').glob('shard-*.gz')):
        with gzip.open(f,'rt') as z:
            for v in map(json.loads,z):
                if v['seed'] in wanted:
                    yield dict(seed=v['seed'],prefix=v['actions'],source=f.name,source_sha256=sha(f));wanted.remove(v['seed'])
        if not wanted:break
def at(row,module,opening=True):
    e=module.make_engine();s=module.make_session(e);f=s.reset(row['seed'])
    changed=[]
    if row.get('adjusted') is not None:
        for a in row['adjusted'][:-1]:f=step(s,f,a)
    else:
        from ... import timed_library
        native=timed_library.make_engine(); archive=timed_library.make_session(native); prev=archive.reset(row['seed'])
        for n,action in enumerate(row['prefix'][:-1]):
            a=action
            if prev.state.vector[7] and (10<=a<60 or 75<=a<100):
                base,width=(10,10) if a<60 else (75,5);target,offset=divmod(a-base,width)
                rows=lambda frame:[frame.state.vector[993+52*k:1045+52*k] for k in range(5)]
                oldrows,newrows=rows(prev),rows(f)
                if oldrows[target]!=newrows[target]:
                    variants=[j for j,r in enumerate(newrows) if r==oldrows[target] and f.supported_actions[base+width*j+offset]]
                    oldslots=[j for j,r in enumerate(oldrows) if r==oldrows[target] and prev.supported_actions[base+width*j+offset]]
                    if len(variants)!=len(oldslots):raise ValueError(('unbound target',n,a,variants,oldslots))
                    a=base+width*variants[oldslots.index(target)]+offset
            if a!=action:changed.append([n,action,a])
            if a>=len(f.supported_actions) or not f.supported_actions[a]:raise ValueError(('historical action unavailable',n,a,f.page,f.action_gaps))
            f=step(s,f,a);prev=step(archive,prev,action)
            assert native._raw.raw_base==e._raw.raw_base,('different physical game',n,action,a)
        row['retargeted']=changed;row['adjusted']=list(row['prefix'])
        for n,old,new in changed:row['adjusted'][n]=new
    old=f;after=step(s,f,row['prefix'][-1]) if opening else f
    return e,s,old,after
def visit(job):
    r,module=job;m={'narrow':split_ending,'wide':timed_offers}[module];e,s,b,f=at(r,m);v=f.state.vector;names=e._source._backend.CARD_IDS
    return dict(**r,module=module,floor=int(v[3]),old=b.page,after=f.page,buttons=[i for i,on in enumerate(f.supported_actions) if on],event=b.state.vector[9],
       relics=[REL[n] for n in v[32:112:2] if n],belt=v[17:22],rng=reader().streams(e._source._env)[1],deck=[[names[row[0]-1],*row] for row in current_deck(e)],raw=witness().describe(e._source._env))
if __name__=='__main__':
    rows=list(originals()); out=[]; unavailable=[]
    with ProcessPoolExecutor(2) as pool:
        jobs=[((r['seed'],m),pool.submit(visit,(r,m))) for r in rows for m in ('wide','narrow')]
        for key,future in jobs:
            try:out.append(future.result())
            except Exception as err:unavailable.append([*key,str(err)])
    write(HERE/'INPUTS.json',out);write(HERE/'UNREACHABLE.json',unavailable)
