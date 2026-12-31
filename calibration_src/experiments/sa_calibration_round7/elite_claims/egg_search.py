from concurrent.futures import ProcessPoolExecutor
from . import discover,survey
from experiments.sa_calibration_round6.reference import write

def run(job):
    group,r=job
    from ..death_family.verify import to
    try:e,s,f=to(survey.old,r['seed'],r['actions'])
    except (AssertionError,ValueError,RuntimeError):return None
    v=f.state.vector
    if v[6:9]!=(2,0,4):return None
    raw=e._source._current.choice_metadata['choices']
    egg=next((survey.REL[int(d['parameters'][0])] for d in raw if d['kind']==2),None)
    if egg not in ('TOXIC_EGG','MOLTEN_EGG','FROZEN_EGG'):return None
    types=[(int(d['parameters'][0]),survey.TYPES[str(int(d['parameters'][0])-1)],int(d['parameters'][1])) for d in raw if d['kind']==1]
    return dict(seed=r['seed'],shard=group,drop=egg,offered=types,page=f.page)
if __name__=='__main__':
    jobs=list(discover.additional())
    with ProcessPoolExecutor(2) as pool:results=[r for r in pool.map(run,jobs) if r]
    write(survey.HERE/'EGG_SEARCH.json',dict(prefixes=len(jobs),eggs=results))
    print(results,flush=True)
