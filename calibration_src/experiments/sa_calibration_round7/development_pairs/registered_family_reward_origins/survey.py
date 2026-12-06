"""Reconstruct the first unverified reward in each route of the same 367-run edition."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from ..following_combat.capture import replay,step
from ..registered_family_candidate import campaign,edition
from ..registered_reward_population.survey import observe,relics,REL,POTIONS
from ..registered_looter_bowl import capture as loot

HERE=Path(__file__).resolve().parent
files=campaign.files
GAP='reward_page_semantics_unverified'

def capture(task):
    path,entry=task
    assert files.sha(path)==entry['record']
    with gzip.open(path,'rt') as inp:saved=json.load(inp)
    data=saved['row'];first=data['first_partial'];assert first['step']==len(data['actions'])
    e,s,f=replay(edition,saved['identity']['job'],data['actions'][:-1])
    pre=observe(e,f);source=e._raw.packet_sha256
    f=step(s,f,data['actions'][-1])
    assert f.page=='REWARD_UNVERIFIED' and tuple(f.action_gaps)==(GAP,) and not any(f.supported_actions)
    v=e._raw.raw_base
    physical=[dict(kind=c['kind_name'],slot=c['slot'],parameters=c['parameters'],available=c['legal'])
              for c in e._raw.choice_metadata['choices']]
    enemies=[]
    if tuple(pre['room'][3:5])==(9,1):
        enemies=loot.enemy_receipt(e._source._env,f.engine_steps)
    record=dict(index=entry['index'],job=saved['identity']['job'],route=entry['record'],
                old_step=len(data['actions']),action=data['actions'][-1],before=pre,physical=physical,
                after=observe(e,f),source=source,after_source=e._raw.packet_sha256,
                belt=[POTIONS.get(k) for k in v[17:17+int(v[16])]],relics=[[REL[k],n] for k,n in relics(v)],
                enemies=enemies)
    dest=HERE/'cases'/f'{entry["index"]:04}.json';files.write(dest,record)
    return dict(index=entry['index'],floor=int(v[3]),before=pre.get('page'),room=pre['room'][3:7],kind=[x['kind'] for x in physical],
                enemies=[m['id'] for m in enemies],receipt=files.sha(dest))

def run():
    audit=files.read(campaign.HERE/'AUDIT_367.json')
    directory=campaign.HERE/'cohort'/audit['signature']/audit['runner']
    result=directory/'RESULT_0_of_1.json';assert files.sha(result)==audit['report_sha256']
    tasks=[]
    for e in files.read(result)['rows']:
        if 'hard' not in e['flags']:continue
        f=directory/'routes'/f'{e["index"]:04}.json.gz'
        with gzip.open(f,'rt') as stream:row=json.load(stream)['row']
        first=row['first_partial']
        if (row['cause']==[GAP] and first and first['after']['gaps']==[GAP] and first['step']==len(row['actions'])):
            tasks.append((f,e))
    (HERE/'cases').mkdir(exist_ok=True)
    with ProcessPoolExecutor(3) as pool:rows=list(pool.map(capture,tasks))
    groups=defaultdict(list)
    for x in rows:groups[(tuple(x['kind']),tuple(x['enemies']),tuple(x['room']))].append(x['index'])
    files.write(HERE/'SURVEY.json',dict(signature=audit['signature'],source=audit['report_sha256'],
                groups=[dict(kinds=k[0],enemies=k[1],room=k[2],indices=v) for k,v in groups.items()],cases=rows))
    print(len(rows),len(groups),flush=True)

if __name__=='__main__':run()
