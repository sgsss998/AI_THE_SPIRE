"""Recover the full input prefix and rejected claim from the original v80 development shards."""
import gzip
import json
from pathlib import Path
from ... import campaign
from ..following_combat.capture import replay, step, legal
from ..combined_hand_and_sear import edition as parent
from ..reward_recheck.survey import observe

HERE = Path(__file__).resolve().parent
BATCH = campaign.RUNS / 'discovery-mix-10000-process-v80'
CASES = (5783, 5965, 7039)

def source(index):
    assert index in CASES
    job = campaign.read(BATCH/'manifest.json')['jobs'][index]
    shard = BATCH/f'shard-{index//100:04d}.jsonl.gz'
    with gzip.open(shard, 'rt') as stream:
        record = json.loads(next(line for i,line in enumerate(stream) if i == index%100))
    assert job['index'] == index and job['seed'] == record['seed'] and record['reason'] == 'step_error'
    assert record['stop']['step'] == len(record['actions'])
    return job, record, shard

def at(index, runtime=parent):
    job, record, _ = source(index)
    return replay(runtime, job, record['actions'])

def run():
    import traceback
    findings=[]
    for index in CASES:
        job,record,shard=source(index)
        e,s,f=at(index)
        ctl=e._inner.delegate;owner=ctl._reward;a=record['stop']['action']
        old=observe(e,f);hw=e._source._env
        row=dict(index=index,job=job,shard_sha256=campaign.sha(shard),trace=record['trace_sha256'],
                 actions=record['actions'],failed_action=a,old_error=record['exception'],owner=str(type(owner)),
                 observed=old,packet=e._raw.packet_sha256,
                 choices={k:str(v) for k,v in getattr(owner,'_actions',{}).items()},layers=[])
        obj=owner
        while obj is not None and len(row['layers'])<10:
            row['layers'].append([type(obj).__name__,list(vars(obj))])
            obj=vars(obj).get('reward',vars(obj).get('delegate'))
        try:
            after=step(s,f,a)
            row['current_after']=[after.page,legal(after)]
        except Exception as ex:
            row['current_error']=str(ex)
            row['current_frames']=[dict(module=Path(t.filename).name,line=t.lineno,function=t.name) for t in traceback.extract_tb(ex.__traceback__)[-16:]]
            env=e._source._env;v=tuple(map(int,env.observe()));row['physical_after']=[list(v[k:k+6]) for k in range(322,706,6) if v[k]]
        findings.append(row)
        print(index,row['owner'],old['holders'],old['relics'],old['offers'],row['choices'],row.get('current_error'),row.get('physical_after'),flush=True)
    campaign.write(HERE/'ROUTES.json',findings)
if __name__=='__main__':run()
