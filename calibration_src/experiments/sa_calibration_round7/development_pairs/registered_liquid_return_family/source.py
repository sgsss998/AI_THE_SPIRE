"""Recover every registered Liquid Memories return over an existing casualty."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ..registered_slime_split_family import source as original
from ..registered_sentry_boundary.source import snapshot
from ..registered_unified_candidate import edition
from ..following_combat.capture import replay,step

HERE=Path(__file__).resolve().parent
files=original.campaign.files
def cases():
    group=files.read(original.HERE/'CLASSIFICATION.json')['rows']
    result=[]
    for c in group:
        job,r=original.registration(original.FOLDER/f'{c["index"]:04}.json.gz')
        if r['stop']['before']['page']=='LIQUID_MEMORIES_DISCARD' and r['stop']['after']['page']=='DELEGATED':
            result.append(c['index'])
    assert len(result)==6
    return result

def capture(i):
    path=original.FOLDER/f'{i:04}.json.gz';job,old=original.registration(path)
    actions=old['actions'];use,choose=actions[-2:]
    assert use in range(70,75) and choose in range(110,170)
    e,s,f=replay(edition,job,actions[:-2]);states=[snapshot(e,f)]
    for a in (use,choose):
        f=step(s,f,a);states.append(snapshot(e,f))
    files.write(HERE/f'CASE_{i}.json',dict(index=i,job=job,actions=[use,choose],state=states,
               source=files.sha(path),raw_baseline=original.PINS[0],old_boundary=len(actions)))
    return i

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        for case in pool.map(capture,cases()):print(case,flush=True)
