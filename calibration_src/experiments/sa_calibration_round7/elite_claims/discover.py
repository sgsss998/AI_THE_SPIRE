from concurrent.futures import ProcessPoolExecutor
import gzip,json
from . import survey

def additional():
    folder=survey.HERE.parent/'runs/discovery-replay-v19'
    for p in sorted(folder.glob('shard-*.gz')):
        for r in map(json.loads,gzip.open(p,'rt')):
            if r['page']=='REWARD_UNVERIFIED' and '/ELITE/' in (r['stop'] or {}).get('after',{}).get('scene',''):
                yield p.name,r
def inspect(job):
    try:return survey.run(job)
    except (AssertionError,ValueError,RuntimeError):return None
if __name__=='__main__':
    jobs=list(additional())[:70]
    with ProcessPoolExecutor(2) as pool:rows=[r for r in pool.map(inspect,jobs) if r]
    survey.write(survey.HERE/'DEVELOPMENT.json',dict(surveyed=len(jobs),rows=rows))
    from collections import Counter
    print(len(rows),Counter(r['drop'] for r in rows),flush=True)
