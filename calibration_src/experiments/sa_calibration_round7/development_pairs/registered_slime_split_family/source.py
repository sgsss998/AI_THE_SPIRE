"""Classify all first death-menu failures and recover every first Slime Boss split."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from silent_env.observation import schema
from ..registered_unified_candidate import campaign,edition
from ..registered_sentry_boundary.source import snapshot
from ..following_combat.capture import replay,step

HERE=Path(__file__).resolve().parent
ORIGINAL=campaign.HERE/'cohort'
PINS=('83dec2cdcb55d68e34d3288c300047f5c44524cab39f528f5c1703472cc6aa10',
      '301604045bfdd78b9eada8a9b7d7362e64be8b88285ffbcf07f913670e3614a5')
FOLDER=ORIGINAL/PINS[0]/PINS[1]/'routes'

def registration(path):
    row=json.loads(gzip.decompress(path.read_bytes()))
    ident, route=row['identity'],row['row']
    assert ident['signature']==PINS[0] and int(path.name[:4])==ident['job']['index']
    assert route['determinism']['matched'] and campaign.receipt(route,ident['job'])==route['audited_process_sha256']
    return ident['job'], route

def classify():
    enums=schema()['enums']
    names={name:{v+1:k for k,v in enums[name].items()} for name in ('MonsterId','CardId','RelicId')}
    def actors(v):
        return [(names['MonsterId'][v[i]],int(v.get(i+1,0)),int(v.get(i+2,0))) for i in range(993,1253,52) if i in v]
    paths=sorted(FOLDER.glob('*.json.gz'))
    assert len(paths)==367
    rows=[];initial=[]
    for path in paths:
        job,route=registration(path)
        partial=route['first_partial'] or {};gaps=(partial.get('after') or {}).get('gaps') or []
        if not gaps or gaps[0]!='death_boundary_unknown':continue
        stop=route['stop']
        assert partial['step']==stop['step']==len(route['actions'])
        old,new=[dict(stop[k]['state_nonzero']) for k in ('before','after')]
        a=stop['action'];before,after=actors(old),actors(new)
        split=len(before)==1 and before[0][0]=='SLIME_BOSS' and {m[0] for m in after} >= {'ACID_SLIME_L','SPIKE_SLIME_L'}
        if split:initial.append(job['index'])
        rows.append(dict(index=job['index'],seed=job['seed'],strategy=job['strategy'],scene=stop['after']['scene'],step=stop['step'],
                         action=a,card=names['CardId'].get(old.get(1253+6*(a%10))) if a<60 else None,
                         relics=[names['RelicId'][old[i]] for i in range(32,112,2) if old.get(i)],
                         before=before,after=after,initial_boss_split=split,record=campaign.files.sha(path)))
    assert len(rows)==59 and len(initial)==11
    campaign.files.write(HERE/'CLASSIFICATION.json',dict(signature=PINS[0],first_death_gaps=len(rows),initial_boss_splits=initial,rows=rows))
    return initial

def capture(index):
    path=FOLDER/f'{index:04}.json.gz'
    job,route=registration(path);actions=route['actions']
    e,s,f=replay(edition,job,actions[:-1])
    pre=snapshot(e,f);after=step(s,f,actions[-1])
    post=snapshot(e,after)
    assert after.action_gaps==('death_boundary_unknown',)
    out=dict(job=job,boundary=len(actions),action=actions[-1],before=pre,after=post,baseline=PINS[0],route=campaign.files.sha(path))
    campaign.files.write(HERE/f'CASE_{index}.json',out)
    return index

if __name__=='__main__':
    selected=classify()
    with ProcessPoolExecutor(3) as pool:
        for i in pool.map(capture,selected):print(i,flush=True)
