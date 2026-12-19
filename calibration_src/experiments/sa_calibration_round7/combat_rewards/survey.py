import json,gzip
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round6.reference import write,read
from .. import opening_inventory
from ..wall.verify import step,legal
from ..event_results import session
from ..event_results.verify import NAMES
HERE=Path(__file__).resolve().parent
V8='304762b07de341dd7618d76b6e72fb703c4affe895817c09fc45268fc97bdb37'


def fixed():
    path=HERE.parent/'regression'/V8/'games.jsonl.gz'
    return [r for r in map(json.loads,gzip.open(path,'rt')) if r['page']=='REWARD_UNVERIFIED']


def run(row):
    e=opening_inventory.make_engine();s=opening_inventory.make_session(e);f=s.reset(row['seed'])
    for i,a in enumerate(row['actions']):
        if a not in legal(f):
            return dict(seed=row['seed'],missing_prefix=i+1,page=f.page)
        prior=f;f=step(s,f,a)
    if f.page!='REWARD_UNVERIFIED':return dict(seed=row['seed'],page=f.page)
    v=prior.state.vector;w=e._source._current.raw_base
    rows=[list(w[j:j+6]) for j in range(322,706,6) if w[j]]
    return dict(seed=row['seed'],page=f.page,before=list(v[3:10]),after=list(w[3:10]),relics=[(NAMES[k],c) for k,c in session.relics(w)],
                belt=list(w[16:22]),rows=rows)


def main():
    rows=fixed()
    with ProcessPoolExecutor(max_workers=2) as pool:out=list(pool.map(run,rows,chunksize=4))
    write(HERE/'V8_FRONTIERS.json',out)
    counts=Counter((r['before'][3],r['before'][5],tuple(int(x[0]) for x in r['rows'])) for r in out if 'before'in r)
    print(counts)


if __name__=='__main__':main()
