"""Apply the same historical jobs and checks to successive, independently signed rule sets."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache,partial
import hashlib
from importlib import import_module
import json
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .calibrated_worker import build
from .registered_unified_candidate import batch,verify as heart
from .registered_joint_boundaries import campaign as shared
from .registered_family_candidate import fixed704 as old_fixed
from .unified_physical_calibration.batch_results import fixed_results

@lru_cache
def suite(name):
    edition=import_module(name)
    path=Path(edition.__file__).resolve()
    geometry=edition.geometry
    run=build(geometry)
    campaign=SimpleNamespace(DEFAULT=name,HERE=path.parent,files=shared.files,receipt=shared.receipt,worker=run)
    fixed=old_fixed.prior
    once=bind(fixed.legacy.old.legacy.once,geometry=geometry)
    play=bind(fixed.legacy.old.legacy.play,once=once)
    return SimpleNamespace(edition=edition,geometry=geometry,campaign=campaign,
         replay=bind(batch.replay,edition=edition,campaign=campaign),
         fixed=bind(fixed.fixed_play,geometry=geometry,perform=play),
         continuation=bind(fixed.play,geometry=geometry,once=once))

def runner_files(name):
    q=suite(name)
    sources=(__file__,q.edition.__file__,batch.__file__,batch.classify.__code__.co_filename,
             build.__code__.co_filename,old_fixed.prior.__file__,old_fixed.prior.legacy.old.__file__,
             old_fixed.prior.legacy.before.__file__,q.edition.parent_geometry.__file__,
             q.edition.integration.__file__,shared.__file__)
    return {str(Path(x).resolve().relative_to(shared.files.HERE)):shared.files.sha(Path(x)) for x in sources}

def replay(name,task):
    return suite(name).replay(task)

def cohort(name,workers):
    q=suite(name);sig=q.edition.interface_signature().state_sha256
    sources=runner_files(name)
    digest=hashlib.sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest()
    folder=q.campaign.HERE/'cohort'/sig/digest
    tasks=batch.registered_tasks(sig,folder)
    with ProcessPoolExecutor(workers) as pool:
        rows=list(pool.map(partial(replay,name),tasks))
    counts=Counter('+'.join(r['flags']) or 'clean' for r in rows)
    result=dict(signature=sig,runner=digest,runner_sources=sources,source_manifest=batch.census.MANIFEST,
                entry=name,shard=0,shards=1,count=len(rows),counts=dict(counts),rows=rows)
    batch.write_atomic(folder/'RESULT_0_of_1.json',(json.dumps(result,indent=2)+'\n').encode())
    return dict(counts)

def environment(name):
    q=suite(name)
    meta=old_fixed.prior.original_campaign.environment(old_fixed.prior.original_campaign.DEFAULT)
    meta.update(entry=name,interface=q.edition.interface_signature().metadata())
    meta['runner_sources'].update(runner_files(name))
    return meta

def fixed_play(task):return suite(task[0]).fixed(task)
def continue_play(task):return suite(task[0]).continuation(task)

def fixed_main(name,workers):
    return bind(old_fixed.prior.legacy.before.main,geometry=suite(name).geometry,
                batch=SimpleNamespace(environment=environment),runner=SimpleNamespace(fixed_play=fixed_play),__file__=__file__)(name,workers)

def fixed_verify(root,name,signature):
    return bind(old_fixed.prior.legacy.old.verify,geometry=suite(name).geometry,
                batch=SimpleNamespace(environment=environment),actual=SimpleNamespace(main=fixed_main,__file__=__file__))(root,name,signature)

def fixed(name,workers):
    q=suite(name)
    fixed_main(name,workers)
    bind(old_fixed.prior.legacy.old.continue_caps,verify=fixed_verify,play=continue_play)(name,workers)
    return bind(fixed_results,campaign=q.campaign,edition=q.edition,fixed=SimpleNamespace(verify=fixed_verify))()

def verify_heart(name):
    q=suite(name)
    return bind(heart.run,edition=q.edition,gym_env=q.edition,HERE=q.campaign.HERE)()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package');parser.add_argument('check',choices=('cohort','fixed','heart'))
    parser.add_argument('--workers',type=int,default=3,choices=range(1,17))
    args=parser.parse_args();name=__package__+'.'+args.package+'.edition'
    if args.check=='heart':verify_heart(name)
    else:print({'cohort':cohort,'fixed':fixed}[args.check](name,args.workers),flush=True)
