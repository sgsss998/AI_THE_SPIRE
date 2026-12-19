"""Reproduce registered reward stops from a completed shard of the current 10k replay."""
import gzip
import json
from pathlib import Path
from ... import campaign
from ..following_combat.capture import replay,step,legal
from ..joint_discovery_replay import edition
from ..reward_recheck.survey import observe
from ..bowl_doll_followups.source import relics,REL,POTIONS,deck

HERE=Path(__file__).resolve().parent
BATCH=campaign.RUNS/'development-joint-rewards-10000'
def source(index):
    job=campaign.read(BATCH/'manifest.json')['jobs'][index]
    shard=BATCH/f'shard-{index//100:04d}.jsonl.gz'
    with gzip.open(shard,'rt') as stream:
        report=json.loads(next(line for i,line in enumerate(stream) if i==index%100))
    assert job['index']==index and job['seed']==report['seed'] and report['reason']=='unsupported'
    return job,report,shard
def run(index):
    job,r,shard=source(index)
    e,s,f=replay(edition,job,r['actions'][:-1]);before=observe(e,f)
    last=r['actions'][-1];f=step(s,f,last);after=observe(e,f);v=e._raw.raw_base;names=e._source._backend.CARD_IDS
    assert f.page=='REWARD_UNVERIFIED' and not legal(f)
    physical=[dict(slot=c['slot'],kind=c['kind_name'],parameters=c['parameters'],legal=c['legal'],ref=c['source_ref']['container']) for c in e._raw.choice_metadata['choices']]
    rows=[list(map(int,v[k:k+6])) for k in range(322,706,6) if v[k]]
    result=dict(index=index,job=job,edition=edition.interface_signature().state_sha256,shard=shard.name,source_sha256=campaign.sha(shard),
        original_trace=r['trace_sha256'],actions=r['actions'],before=before,after=after,physical=physical,rows=rows,
        held=[[REL[k],n] for k,n in relics(v)],belt=[POTIONS.get(v[17+j]) for j in range(int(v[16]))],
        deck=[[names[int(k)-1],u] for k,u in deck(v)],stats=list(v[:26]),packet=e._raw.packet_sha256)
    campaign.write(HERE/f'CASE_{index}.json',result)
    print(index,before['page'] if 'page' in before else list(before),last,after['offers'],result['belt'],result['held'],flush=True)
if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:run(int(arg))
