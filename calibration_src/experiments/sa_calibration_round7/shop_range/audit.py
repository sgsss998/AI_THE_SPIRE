"""Independently inventory the original discovery decisions with a partial shop mask."""
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from importlib import import_module

from experiments.public_shop.session import shop_rows
from experiments.sa_calibration_round7.wall.verify import step, legal
from experiments.sa_calibration_round6.reference import write
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
GAP='shop_potions_relics_cancel_and_full_native_mask_unverified'
ENUM=schema()['enums']
def reverse(key):
    return {i+1:n for n,i in ENUM[key].items()}
REL=reverse('RelicId')
POT=reverse('Potion')

def inputs(version=17):
    path=HERE.parent/'runs'/f'discovery-300-v{version}'
    return [r for f in sorted(path.glob('shard-*.jsonl.gz')) for line in gzip.open(f,'rt') if GAP in (r:=json.loads(line))['action_gap_counts']]

def one(arg):
    r,module=arg
    rt=import_module(module); e=rt.make_engine(); s=rt.make_session(e); f=s.reset(r['seed']); cases=[]
    for index,a in enumerate(r['actions']):
        if f.page.startswith('SHOP_'):
            v=f.state.vector;raw=e._inner._parent.state.vector
            belt=[POT.get(x,'-') for x in v[17:17+int(v[16])]]
            held=[REL[x] for x in v[32:32+2*int(v[23]):2]]
            offers=legal(f);chunks=[]
            if f.page=='SHOP_SCREEN':
                for j,(slot,row) in enumerate(shop_rows(raw)):
                    if row[5] and 110+j not in offers:
                        name=REL[row[1]] if row[0]==2 else POT[row[1]] if row[0]==3 else str(row[1])
                        chunks.append((110+j,slot,row[0],name,row[3]))
            cases.append(dict(step=index,action=a,page=f.page,complete=f.policy_mask is not None,
                gaps=f.action_gaps,legal=offers,held=held,belt=belt,missing_affordable=chunks))
        if a not in legal(f):break
        f=step(s,f,a)
    return dict(seed=r['seed'],strategy=r['strategy'],cases=cases)

if __name__=='__main__':
    import sys
    module=sys.argv[1] if len(sys.argv)>1 else 'experiments.sa_calibration_round7.linked_treasures'
    outfile=sys.argv[2] if len(sys.argv)>2 else 'BASELINE.json'
    with ProcessPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(one,[(r,module) for r in inputs()]))
    write(HERE/outfile,results)
    rows=[c for r in results for c in r['cases']]
    print(len(results),len(rows),Counter(c['page'] for c in rows if c['gaps']),Counter((m[2],m[3]) for c in rows for m in c['missing_affordable']).most_common(60))
