"""Recover both sides of each previously unseen combat stop under its registered process state."""
import gzip,json
from .. import campaign,courier_process_sales
from ..ordinary_pairs.boundaries import physical
from ..wall.verify import step,legal
from ..death_family.session import r3

HERE=campaign.HERE/'development_pairs'/'courier-stops-200'
def rows():
    folder=campaign.RUNS/'discovery-courier-200-v70'
    manifest=campaign.read(folder/'manifest.json')
    jobs={j['seed']:j for j in manifest['jobs']}
    for file in sorted(folder.glob('shard-*.jsonl.gz')):
        with gzip.open(file,'rt') as lines:
            for line in lines:
                row=json.loads(line)
                if row['cause']==['death_boundary_unknown']:yield jobs[row['seed']],row

def run():
    for job,reference in rows():
        seed=job['seed'];spec=job['process_rng']
        e=courier_process_sales.make_engine(process_words=spec['initial_words'],purchase_sound=spec['shop_pitch'])
        s=courier_process_sales.make_session(e);f=s.reset(seed)
        actions=reference['actions'];states=[]
        for i,aid in enumerate(actions):
            if i>=len(actions)-4:states.append(physical(e,f))
            f=step(s,f,aid)
        states.append(physical(e,f))
        assert f.page==reference['page'] and not legal(f) and f.engine_steps==reference['engine_steps']
        names=[(m['id'],m['hp'],m['powers']) for m in states[-1]['actor']['rows']]
        campaign.write(HERE/f'{seed}.json',dict(seed=seed,process_rng=spec,strategy=job['strategy'],actions=actions,
                     registered_trace=reference['trace_sha256'],history=states))
        print(seed,names,states[-1]['selection']['task_name'],flush=True)
if __name__=='__main__':run()
