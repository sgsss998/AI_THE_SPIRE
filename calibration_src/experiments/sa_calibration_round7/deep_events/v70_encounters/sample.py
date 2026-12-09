from pathlib import Path
from functools import lru_cache
import gzip,json
from ... import courier_process_sales as base
from ...grids.verify import step
from ...bonfire_colorless.verify import keys
from ...shop_range.audit import REL,POT
from ...deep_events.augmenter.session import current_deck,reader
from experiments.sa_calibration_round6.reference import read,write
HERE=Path(__file__).resolve().parent
RUN=HERE.parents[1]/'runs/discovery-courier-200-v70'
GOOP=7701612588646641355
AUGMENT=8011059893217155464
MATCH=7200920478373047171
@lru_cache
def source(seed):
    for p in sorted(RUN.glob('shard-*.gz')):
        with gzip.open(p,'rt') as fp:
            for line in fp:
                r=json.loads(line)
                if r['seed']==seed:return r
    raise LookupError(seed)
def at(seed,edition=base,stop=None):
    r=source(seed);proc=r['process_rng'];e=edition.make_engine(process_words=tuple(proc['process_initial_words']),purchase_sound=proc['audible_purchase'])
    s=edition.make_session(e);f=s.reset(seed)
    for i,a in enumerate(r['actions'][:stop]):
        if a not in keys(f):raise ValueError((i,a,f.page,keys(f)))
        f=step(s,f,a)
    return e,s,f

def snapshot(seed,edition,stop):
    e,s,f=at(seed,edition,stop);v=f.state.vector;names=e._source._backend.CARD_IDS
    return dict(seed=seed,step=len(source(seed)['actions'][:stop]),page=f.page,rights=keys(f),gaps=f.action_gaps,resource=v[:6],
        held=[(REL[i],v[j+1]) for j in range(32,112,2) if (i:=int(v[j]))],belt=[POT.get(int(i)) for i in v[17:22]],
        deck=[[names[r[0]-1],*r] for r in current_deck(e)],rng=reader().streams(e._source._env)[1],quote=v[2968:2988])
if __name__=='__main__':
    ans=[]
    for seed,n in [(GOOP,93),(AUGMENT,348),(MATCH,278)]:
        v=snapshot(seed,base,n);ans.append(v);print(seed,v['page'],v['held'],[q[0] for q in v['deck']],flush=True)
    write(HERE/'INPUTS.json',ans)
