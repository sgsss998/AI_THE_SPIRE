"""Verify or resume the original fixed 704 registration. Archive continuations separately."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import gzip,json
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import campaign
from ..late_shops.courier.training import fixed_evidence as evidence,continued_caps as caps,resume704, fixed704 as legacy
from ..ordinary_pairs.reward_inventory.map_return.integration import batch,fixed as actual,geometry
from ..acceptance import gate
from ..seven_runner.register import exclusive

def verify(root,name,signature):
    module=import_module(name)
    with geometry.for_runtime(module):geometry.describe(module.interface_signature())
    gate.require(module.interface_signature().metadata()==signature,'Unknown fixed interface')
    directory=root/'experiments/sa_calibration_round7/regression'/signature['state_sha256']
    meta=gate.read(directory/'process-manifest.json')
    gate.require(meta['source_manifest_sha256']=='d6edc4c023b74c8b6368aecdb6145ad2285cbe31962e2ad9be7449f17269726d','Wrong original 704 words')
    gate.require(meta['runner_sources']==batch.environment(name)['runner_sources'],'Fixed prover inputs changed')
    return bind(evidence.verify,fixed704=actual)(root,name,signature)

def resume(name,workers):
    return resume704.run(name,workers,execute=actual.main)

def play(task):
    module=import_module(task[0])
    with geometry.for_runtime(module):
        legacy_wide=SimpleNamespace(once=bind(legacy.once,geometry=geometry),old=legacy.old,episode=legacy.episode,original=legacy.original)
        return bind(caps.play,fixed704=legacy_wide)(task)

def continue_caps(name,workers):
    module=import_module(name);sig=module.interface_signature().metadata()
    base=campaign.HERE/'regression'/sig['state_sha256'];raw=verify(campaign.HERE.parents[1],name,sig)
    jobs=gate.read(base/'process-manifest.json')['jobs']
    with gzip.open(base/'games.jsonl.gz','rt') as stream:
        tasks=[(name,row,jobs[i]) for i,line in enumerate(stream) if (row:=json.loads(line))['reason']=='cap']
    path=base/'CONTINUED_CAPS.json'
    if path.exists():return evidence.verify_continuations(campaign.HERE.parents[1],sig,raw)
    with ProcessPoolExecutor(workers) as pool:rows=list(pool.map(play,tasks))
    gate.require(all(r['outcome'] in gate.NATURAL for r in rows),'An unfinished continuation cannot count')
    exclusive(path,dict(interface=sig,original_archive_sha256=raw['archive_sha256'],process_registration_sha256=raw['manifest_sha256'],
                     naturally_completed=len(rows),cases=rows))
    return evidence.verify_continuations(campaign.HERE.parents[1],sig,raw)

def require_clean(root,signature,base):
    continued=evidence.verify_continuations(root,signature,base)
    gate.require(continued['natural_total']==704 and not base['partial_menus_in_games'],'The fixed 704 still have an incomplete menu or unexplained ending')
    if continued['continued']:
        plan=gate.read(root/'experiments/sa_calibration_round7/regression'/signature['state_sha256']/'CONTINUED_CAPS.json')
        gate.require(all(r['incomplete_action_sets']==0 for r in plan['cases']),'A fixed continuation still has incomplete menus')
    return continued

if __name__=='__main__':
    cli=ArgumentParser();cli.add_argument('mode',choices=('verify','resume','continue'));cli.add_argument('--edition',required=True);cli.add_argument('--workers',type=int,choices=range(1,5),default=2);a=cli.parse_args()
    if a.mode=='verify':
        sig=import_module(a.edition).interface_signature().metadata();print(verify(campaign.HERE.parents[1],a.edition,sig))
    elif a.mode=='resume':resume(a.edition,a.workers)
    else:print(continue_caps(a.edition,a.workers))
