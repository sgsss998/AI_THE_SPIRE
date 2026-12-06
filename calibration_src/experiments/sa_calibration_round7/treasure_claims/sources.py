import gzip
import json
from pathlib import Path
from .. import city_rewards as old
from ..death_family.verify import to
from ..event_results.session import relics,deck
from ..shop_range.audit import REL,POT
from ..shop_range.followup import effects as fx

HERE=Path(__file__).resolve().parent
def runs():
    expected={r['seed'] for r in json.loads((HERE.parent/'reward_family/V21_SURVEY.json').read_text()) if r['post'][5]==6}
    paths=sorted((HERE.parent/'runs/discovery-300-v21').glob('shard-*.gz'))
    for p in paths:
        for r in map(json.loads,gzip.open(p,'rt')):
            if r['seed'] in expected:
                yield p,r
                expected.remove(r['seed'])
    assert not expected,expected
    p=HERE.parent/'deep_state/gremlin_summons/camp-v23.json'
    yield p,json.loads(p.read_text())

def summarize(job):
    p,r=job;e,s,f=to(old,r['seed'],r['actions']);k=e._inner.delegate._delegate._session
    v=k._current.raw_base
    rows=[(d['kind'],d['parameters'][0]) for d in k._current.choice_metadata['choices']]
    checks=[]
    for j,(kind,item) in enumerate(rows):
        if not f.page=='REWARD_UNVERIFIED':break
        a=k._env.clone();init=fx.reader().streams(a)[1];a.step(81+j);w=tuple(a.observe())
        changes=[(i,x,y) for i,(x,y) in enumerate(zip(v[:112],w[:112])) if x!=y and i not in (6,8,24)]
        checks.append((kind,REL.get(int(item)) if kind==2 else item,changes,[(i,x,y) for i,(x,y) in enumerate(zip(deck(v),deck(w))) if x!=y],init!=fx.reader().streams(a)[1]))
    return r['seed'],len(r['actions']),f.page,[(REL[int(i)],int(n)) for i,n in relics(v)],list(v[12:22]),checks
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as pool:
        for res in pool.map(summarize,runs()):print(res,flush=True)
