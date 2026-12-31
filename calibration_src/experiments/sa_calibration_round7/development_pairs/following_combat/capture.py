from pathlib import Path
import gzip,json
from ... import campaign,settled_process_branches as v71,process_event_and_retain as v72
from ...late_shops.courier.training import campaign as engine
from ..gremlin_thieves import probe
from ...death_family.verify import step
from ...wall.verify import legal

HERE=Path(__file__).parent
def jobs():
    folder=campaign.RUNS/'discovery-courier-200-v72'
    manifest=campaign.read(folder/'manifest.json')
    job=manifest['jobs'][68]
    with gzip.open(folder/'shard-0000.jsonl.gz','rt') as s:row=json.loads(next(line for i,line in enumerate(s) if i==68))
    assert row['seed']==job['seed']==4963285894029671703 and row['reason']=='unsupported' and row['engine_floor']==7
    yield v72,job,row
    for i in (225,378):
        source=campaign.read(HERE.parent/'process-recheck-v57-v71'/f'{i}.json')
        j=source['job'];_,data=engine.worker(j,v71.__name__,2000);r=json.loads(data)
        assert r['trace_sha256']==source['after']['trace']
        yield v71,j,r
def replay(module,job,actions):
    spec=job['process_rng']
    e=module.make_engine(process_words=spec['initial_words'],purchase_sound=spec['shop_pitch']);s=module.make_session(e);f=s.reset(job['seed'])
    for a in actions:f=step(s,f,a)
    return e,s,f
def run():
    for module,j,r in jobs():
        a=r['actions'];e,s,f=replay(module,j,a[:-4]);frames=[]
        for aid in a[-4:]:
            frames.append(probe.snapshot(e,f));f=step(s,f,aid)
        frames.append(probe.snapshot(e,f))
        result=dict(seed=j['seed'],source=module.__name__,job=j,actions=a,original_seed_source_trace=r['trace_sha256'],
                    original_stop_reason=r['cause'],frames=frames)
        campaign.write(HERE/f"{j['seed']}.json",result)
        print(j['seed'],len(a),a[-4:],f.action_gaps,[(x['id'],x['hp'],x['powers']) for x in frames[-1]['rows']['rows']],flush=True)
if __name__=='__main__':run()
