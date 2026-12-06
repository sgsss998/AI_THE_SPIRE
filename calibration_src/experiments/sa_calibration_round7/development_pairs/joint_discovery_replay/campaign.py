"""Replay the fixed development registrations; model actions and process bytes remain tied to the selected game."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_shop_bandits import campaign as prior
from . import cohorts
from .worker import worker

DEFAULT=__package__+'.edition'
HERE=Path(__file__).resolve().parent
files=campaign=prior.files
receipt,geometry,process=prior.receipt,prior.geometry,prior.process
run_job=prior.run_job
LOCAL=('edition.py','core_entry.py','process_entry.py','map_entry.py','panache_entry.py','campaign.py','cohorts.py','worker.py','fixed.py','smoke.py','check_registration.py','verify.py')
PACKAGE_RECEIPTS={
    'combined_shop_bandits/FILES.json':'9f2a2eac726ce948de6b53d34be298c3a48f4af681ab8431f19e16e0ad5c2dae',
    'discovery_after_casualty/FILES.json':'f62aea7ad3b93023f04d2060be43cc61a517c435a294abc265337d923af16e21',
    'ectoplasm_elite_claims/FILES.json':'876a20ee08dafe9619f707ed4f6f9f2126d852caa83c966199ff74f606c42da3',
    'three_key_endgame/PUBLISH_TWINS.json':'1584d3baa0817b223b1d02cff60445004c09f1d6c821b5e27f57ec8c1a4b4954',
}

def environment(name):
    if name!=DEFAULT:raise ValueError('Wrong signed development edition')
    report=bind(prior.environment,DEFAULT=DEFAULT)(name)
    hashes=report['runner_sources']
    for fn in LOCAL:
        path=HERE/fn;hashes[str(path.relative_to(files.HERE))]=files.sha(path)
    for fn,receipt_sha in PACKAGE_RECEIPTS.items():
        path=HERE.parent/fn
        if files.sha(path)!=receipt_sha:raise ValueError('Changed release inventory '+fn)
        hashes[str(path.relative_to(files.HERE))]=files.sha(path)
        document=files.read(path)
        root=files.HERE.parents[1] if 'PUBLISH' in path.name else path.parent
        for rel,expected in document['files'].items():
            artifact=(root/rel).resolve()
            if files.sha(artifact)!=expected:raise ValueError('Altered frozen source '+rel)
            hashes[str(artifact.relative_to(files.HERE.resolve()))]=expected
    for path in (HERE.parent/'full_process_replay.py',files.HERE/'ordinary_pairs/reward_inventory/map_return/integration/batch.py',
                 files.HERE/'deep_state/historical_routes/current/build_paths/panache/count.cpp'):
        hashes[str(path.relative_to(files.HERE))]=files.sha(path)
    report['policy_revision']+=', registered 200/10000 development cohorts, signed reward/offer/terminal rules'
    return report

def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('name')
    cli.add_argument('--replay-cohort',required=True,choices=cohorts.SOURCES)
    cli.add_argument('--count',type=int)
    cli.add_argument('--workers',type=int,default=3,choices=range(1,17))
    a=cli.parse_args();a.count=cohorts.SOURCES[a.replay_cohort][0] if a.count is None else a.count
    if not a.name.replace('-','').isalnum() or a.name in cohorts.SOURCES or a.name.startswith('acceptance-'):
        cli.error('Use a separate development result name')
    a.edition=DEFAULT;a.cap=2000;a.purpose='development-replay'
    path=files.RUNS/a.name/'manifest.json'
    if path.exists():cohorts.resume(files.read(path),a.replay_cohort,a.count,a.cap)
    else:cohorts.fields(a.replay_cohort,a.count,a.cap)
    return bind(files.execute,environment=environment,worker=worker,new_manifest=cohorts.manifest)(a)

if __name__=='__main__':main()
