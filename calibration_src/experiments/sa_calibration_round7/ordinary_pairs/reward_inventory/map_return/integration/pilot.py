"""Exercise the development batch (including resume) and fixed-704 worker without using holdout data."""
from argparse import Namespace
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..... import campaign
from . import batch,runner,edition,fixed

def run():
    with TemporaryDirectory() as temporary:
        temp=Path(temporary);name='development-first-job';folder=temp/name
        a=Namespace(edition=edition.__name__,name=name,count=1,cap=2000,purpose='development-replay',replay_cohort=batch.SOURCE,workers=1)
        execute=bind(campaign.execute,RUNS=temp,environment=batch.environment,new_manifest=batch.manifest,worker=runner.worker)
        execute(a)
        first_source=campaign.read(campaign.RUNS/batch.SOURCE/'manifest.json')['jobs'][0]
        assert campaign.read(folder/'manifest.json')['jobs']==[first_source]
        shard=next(folder.glob('shard-*.jsonl.gz'))
        with gzip.open(shard,'rt') as src:job=json.loads(src.readline())
        dig=campaign.sha(shard)
        execute(a)
        assert dig==campaign.sha(shard)
        assert job['determinism']['matched'] and job['reason'] in ('loss','win') and job['process_rng']['process_initial_words']==first_source['process_rng']['initial_words']
        provisional={k:job[k] for k in ('seed','strategy','reason','engine_floor','model_interface','determinism','process_rng')}
    prev=fixed.previous.original;regfile=prev.HERE/'regression'/edition.BASE_HASH/'process-manifest.json';src=prev.PARENT/'regression/RESULT.json'
    assert prev.sha(src)==prev.read(regfile)['reference_sha256']
    regs=prev.read(regfile)['jobs'];idx=next(j['index'] for j in regs if j['seed']==4000025)
    record=prev.read(src)['records'][idx];j=regs[idx];assert record['seed']==j['seed']
    with ProcessPoolExecutor(1) as pool:ix,out=pool.submit(runner.fixed_play,(edition.__name__,record,j)).result()
    assert ix==idx and out['repeat']['matched'] and out['process_rng']['process_initial_words']==j['initial_words']
    report=dict(discovery=provisional,discovery_source_registration=first_source,confirmed_resume=True,
                fixed_source_registration=j,fixed={k:out[k] for k in ('seed','reason','engine_floor','repeat','process_rng')})
    campaign.write(batch.HERE/'PILOT.json',report)
    print(provisional['reason'],out['reason'],flush=True)
if __name__=='__main__':run()
