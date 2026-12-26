"""Recover the decision that opened each unresolved permanent-card menu."""
import gzip
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from ..following_combat.capture import replay, step
from ..registered_family_candidate import campaign, edition
from ..registered_permanent_grids.capture import snapshot
from ..registered_reward_bottles.source import OLD
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
GAP='permanent_grid_task_origin_or_occurrence_binding_unverified'

def capture(task):
    index,signature=task
    files=campaign.files
    registered=files.read(OLD/'first_boundaries'/signature/f'{index:04}.json')
    route=next((OLD/'cohort'/signature).glob(f'*/routes/{index:04}.json.gz'))
    assert files.sha(route)==registered['route']
    with gzip.open(route,'rt') as stream:
        data=json.load(stream)['row']
    prefix=data['actions'][:registered['step']]
    e,s,f=replay(edition,registered['job'],prefix[:-1])
    before=snapshot(e,f)
    f=step(s,f,prefix[-1])
    after=snapshot(e,f)
    assert after['packet']==registered['after']['packet'] and before['packet']==registered['before']['packet']
    enums=schema()['enums']
    events={v+1:k for k,v in enums['Event'].items()}
    relics={v+1:k for k,v in enums['RelicId'].items()}
    event=events.get(before['resources'][9])
    button=prefix[-1]
    relic=None
    if before['page']=='BOSS_RELIC_PICKER':
        choice=before['choices'][button-110]
        assert choice['kind_name']=='RELIC'
        relic=relics[choice['parameters'][0]]
    evidence=HERE/f'CASE_{index}.json'
    files.write(evidence,dict(job=registered['job'],old_route=files.sha(route),prefix=prefix,
               edition=edition.interface_signature().state_sha256,before=before,after=after))
    return dict(index=index,source=event or relic,action=button,floor=after['floor'],
                task=after['selection']['grid_task_enum'],menu=len(after['choices']),
                belt=after['belt'],gaps=after['gaps'],evidence=files.sha(evidence))

def run():
    manifest=campaign.files.read(OLD/'FIRST_BOUNDARIES.json')
    cases=[(x['index'],manifest['signature']) for x in manifest['index'] if GAP in x['gaps']]
    with ProcessPoolExecutor(2) as pool:
        rows=list(pool.map(capture,cases))
    campaign.files.write(HERE/'SURVEY.json',dict(source=campaign.files.sha(OLD/'FIRST_BOUNDARIES.json'),rows=rows))
    for r in rows:print(r['index'],r['source'],r['task'],r['menu'],r['belt'])

if __name__=='__main__':run()
