"""Examine all 25 remaining reward stops recorded in the signed 170-episode review."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import defaultdict
import json
from ... import campaign
from ..registered_stage_calibration import edition
from ..registered_encounters import recheck
from ..combined_hand_and_sear.campaign import run_job
from ..following_combat.capture import replay,step,legal
from ..reward_recheck.survey import observe
from ..bowl_doll_followups.source import relics,REL,POTIONS

HERE=Path(__file__).resolve().parent
def one(pair):
    job,old=pair;i=job['index']
    path=HERE/'cases'/f'{i}.json'
    if path.exists():
        record=campaign.read(path)
        assert record['source_trace']==old['trace'] and record['signature']==edition.interface_signature().state_sha256
        return record
    _,encoded=run_job(job,edition.__name__,2000)
    r=json.loads(encoded)
    assert r['determinism']['matched']
    result=dict(index=i,source_trace=old['trace'],job=job,signature=edition.interface_signature().state_sha256,
                reason=r['reason'],page=r['page'],cause=r['cause'],floor=r['engine_floor'],partial=r['incomplete_action_sets'],
                trace=r['trace_sha256'],inputs=r['actions'])
    if r['reason']=='unsupported' and r['page']=='REWARD_UNVERIFIED':
        e,s,f=replay(edition,job,r['actions'][:-1]);before=observe(e,f)
        f=step(s,f,r['actions'][-1]);v=e._raw.raw_base
        assert not legal(f) and f.page==r['page']
        result.update(before=before,after=observe(e,f),held=[[REL[k],n] for k,n in relics(v)],
            belt=[POTIONS.get(v[17+j]) for j in range(int(v[16]))],
            physical=[dict(slot=c['slot'],kind=c['kind_name'],parameters=c['parameters'],legal=c['legal'],
                           container=c['source_ref']['container']) for c in e._raw.choice_metadata['choices']],
            rewards=[list(map(int,v[k:k+6])) for k in range(322,706,6) if v[k]],packet=e._raw.packet_sha256)
    campaign.write(path,result)
    return result
def run():
    cases=campaign.read(recheck.HERE/'RECHECK.json')['cases']
    jobs={c['job']['index']:c['job'] for c in campaign.read(recheck.HERE/'COHORT.json')['cases']}
    tasks=[(jobs[c['index']],c) for c in cases if c['reason']=='unsupported' and c['page']=='REWARD_UNVERIFIED']
    assert len(tasks)==25
    (HERE/'cases').mkdir(exist_ok=True)
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(one,tasks))
    groups=defaultdict(list)
    for r in rows:
        key=(r['reason'],r['page'],tuple(c['kind'] for c in r.get('physical',[])))
        groups[key].append(r['index'])
    campaign.write(HERE/'GROUPS.json',dict(source=campaign.sha(recheck.HERE/'RECHECK.json'),
         signature=edition.interface_signature().state_sha256,cases=len(rows),
         groups=[dict(reason=k[0],page=k[1],physical=k[2],indices=v) for k,v in groups.items()]))
if __name__=='__main__':run()
