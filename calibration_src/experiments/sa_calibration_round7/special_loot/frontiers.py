import gzip,json,importlib
from concurrent.futures import ProcessPoolExecutor
from ..combat_rewards.survey import HERE,write
from ..wall.verify import step,legal
from ..event_results.session import relics
from ..event_results.verify import NAMES

def run(job):
    module,row=job
    base=importlib.import_module(module);e=base.make_engine();s=base.make_session(e);f=s.reset(row['seed'])
    for a in row['actions']:before=f;f=step(s,f,a)
    assert f.page==row['page']
    v=before.state.vector;w=e._source._current.raw_base
    return dict(seed=row['seed'],pre=list(v[3:10]),post=list(w[3:10]),last_input=row['actions'][-1],
                inventory=[NAMES[k] for k,c in relics(w)],belt=w[16:22],
                rows=[w[i:i+6] for i in range(322,706,6) if w[i]],before_choices=legal(before))

if __name__=='__main__':
    for prefix in ('505ff29a1','d5f6d4de4','aae7f14e6'):
        root=next((HERE.parent/'regression').glob(prefix+'*'))
        module=json.loads((root/'RESULT.json').read_text())['edition']
        rows=[x for x in map(json.loads,gzip.open(root/'games.jsonl.gz','rt')) if x['page']=='REWARD_UNVERIFIED']
        with ProcessPoolExecutor(max_workers=2) as pool:res=list(pool.map(run,[(module,x) for x in rows],chunksize=2))
        write(HERE.parent/'special_loot'/('FRONTIERS_'+prefix+'.json'),res)
