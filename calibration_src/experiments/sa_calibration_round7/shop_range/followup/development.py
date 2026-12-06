"""Take a reproducible, strategy-balanced cross-section from committed development shards."""
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict,Counter
import gzip,json
from pathlib import Path
from experiments.sa_calibration_round6.reference import sha,write
from .. import audit
HERE=Path(__file__).resolve().parent
FOLDER=HERE.parents[1]/'runs/discovery-replay-v19'

def select():
    base={r['seed'] for f in (HERE.parents[1]/'runs/discovery-300-v17').glob('shard-*.gz') for line in gzip.open(f,'rt') if (r:=json.loads(line))}
    blocks=sorted(FOLDER.glob('shard-*.gz'))[:8]
    candidates=defaultdict(list);rids=[];counts=Counter()
    for f in blocks:
        for line in gzip.open(f,'rt'):
            r=json.loads(line);rids.append(r['seed'])
            if r['seed'] in base:continue
            if audit.GAP in r['action_gap_counts']:
                counts[r['strategy']]+=1;candidates[r['strategy']].append(r)
    selected=[r for st in sorted(candidates) for r in candidates[st][:16]]
    return blocks,selected,counts,len(rids)

if __name__=='__main__':
    from .. import candidate
    import sys
    blocks,selected,counts,n=select();mod=sys.argv[1] if len(sys.argv)>1 else candidate.__name__
    with ProcessPoolExecutor(max_workers=2) as pool:result=list(pool.map(audit.one,[(r,mod) for r in selected]))
    out=HERE/(sys.argv[2] if len(sys.argv)>2 else 'NEW_ROUTES.json')
    write(out,dict(module=mod,shards={p.name:sha(p) for p in blocks},cohort_episodes=n,
               eligible=counts,selected=len(result),selected_strategies=Counter(r['strategy'] for r in result),games=result))
    print(n,counts,len(result),sum(len(r['cases']) for r in result))
