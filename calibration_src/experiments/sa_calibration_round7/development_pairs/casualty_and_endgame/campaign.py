"""Replay the fixed development registrations; model actions and process bytes remain tied to the selected game."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..joint_discovery_replay import campaign as prior
from . import cohorts
from .worker import worker

DEFAULT=__package__+'.edition'
HERE=Path(__file__).resolve().parent
files=campaign=prior.files
receipt,geometry,process=prior.receipt,prior.geometry,prior.process
run_job=prior.run_job
LOCAL=('edition.py','core_entry.py','process_entry.py','map_entry.py','panache_entry.py','campaign.py','cohorts.py','worker.py','fixed.py','smoke.py','check_registration.py','verify.py','originals.py','endgame.py')
PACKAGE_RECEIPTS = {
    'joint_discovery_replay/FILES.json': '848d6170b17dbbcc9bc908a2402c2c6aed1fc95f8d20d2e6764973a51efab579',
    'discovery_boss_healing/FILES.json': '743dfb3491db06b41d769d975fa91f28a2719aee83e2ed86529b5534819165b4',
    'louse_eviscerate/FILES.json': 'f9f6963968a80003c42ebf0d16d4e8c335a288fa3872dca661f0418a06f65b1e',
    'bowl_doll_followups/FILES.json': '584396141178e767b09258e5c9013be9e38062cf9b124e317e7e6b37ef08dfb9',
    'library_egg_belt/FILES.json': '39622d08d7acc6edae5cb52fa4d861fa3067f32f5144d7a651421429d075ebc7',
    'three_key_endgame/PUBLISH_CULTISTS.json': 'd59dca184e340034997e111a78e0d6318a7e7324c6ed8d2acdf04b318af70cda',
    'three_key_endgame/PUBLISH_DREAM.json': '2aafb5e287534c414019e21d043dbdd93706bea9f9589e1477da0259df05a1d2',
    'fresh_shop_bandits/FILES.json': '24bbdebbcaeb0e0a7b8635c66d8cd19e2dac518f197a79505c66bcede6e3cb32',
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
        root=files.HERE.parents[1] if 'PUBLISH' in path.name else files.HERE if path.parent.name=='fresh_shop_bandits' else path.parent
        for rel,expected in document['files'].items():
            artifact=(root/rel).resolve()
            if files.sha(artifact)!=expected:raise ValueError('Altered frozen source '+rel)
            hashes[str(artifact.relative_to(files.HERE.resolve()))]=expected
    for path in (HERE.parent/'full_process_replay.py',files.HERE/'ordinary_pairs/reward_inventory/map_return/integration/batch.py',
                 files.HERE/'deep_state/historical_routes/current/build_paths/panache/count.cpp'):
        hashes[str(path.relative_to(files.HERE))]=files.sha(path)
    report['policy_revision']+=', registered 200/10000 development cohorts, complete ten-case offer family with floor-50 and floor-51 rules'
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
