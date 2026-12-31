"""Repeat the entire registered 10,000-game discovery cohort on a single signed process-aware edition."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import campaign
from ..late_shops.courier.training import campaign as process
from .v77 import campaign as audited

SOURCE = 'discovery-mix-10000-v57'
SOURCE_SHA = '9f3c5d33e257aef880803a5505c06bf85eba3b5a62ffb382b8ee3e325a53b862'
ASSIGNED_SHA = '1ad9fe1809284b75b98700912cb1630ba4c9c75051a0d6ca84fc10996a5c07be'

def inputs():
    source = campaign.RUNS / SOURCE / 'manifest.json'
    assignments = Path(__file__).parent / 'process-recheck-v57-10000-v76/manifest.json'
    if campaign.sha(source) != SOURCE_SHA or campaign.sha(assignments) != ASSIGNED_SHA:
        raise ValueError('The registered development cohort or its first process assignment changed')
    src = campaign.read(source)
    master = 'r7-process-calibration|' + SOURCE_SHA
    jobs = process.process_jobs(src['jobs'], master)
    original = campaign.read(assignments)
    assert src['purpose'] == 'development-replay' and src['cap'] == 2000
    assert [j['index'] for j in jobs] == list(range(10000)) and len({j['seed'] for j in jobs}) == 10000
    assert len({tuple(j['process_rng']['initial_words']) for j in jobs}) == len(jobs)
    assert original['source_manifest'] == SOURCE_SHA and original['process_assignment'] == master
    assert len(original['jobs']) == 1028 and all(j == jobs[j['index']] for j in original['jobs'])
    return jobs, master

def environment(edition):
    evidence = audited.environment(edition)
    path = Path(__file__)
    evidence['runner_sources'][str(path.relative_to(campaign.HERE))] = campaign.sha(path)
    evidence['policy_revision'] = evidence['policy_revision'].replace('v76 process words replayed', 'declared deterministic process calibration for v57 discovery cohort')
    return evidence

def registration(folder, count, cap, env, purpose, replay):
    assert (count,cap,purpose,replay) == (10000,2000,'development-replay',SOURCE)
    jobs,master = inputs()
    data = dict(created=datetime.now(timezone.utc).isoformat(), environment=env, cap=cap,
                purpose=purpose, replay_cohort=SOURCE, source_manifest_sha256=SOURCE_SHA,
                source_assignment_sha256=ASSIGNED_SHA, process_master=master, jobs=jobs,
                verification='Every registered game, assigned strategy and process repeated independently; development only.')
    campaign.write(folder/'manifest.json',data)
    return data

def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('name')
    cli.add_argument('--edition',required=True)
    cli.add_argument('--workers',type=int,default=3,choices=range(1,9))
    args = cli.parse_args()
    if not args.name.replace('-','').isalnum() or args.name==SOURCE:cli.error('A separate discovery result is required')
    args.count,args.cap,args.purpose,args.replay_cohort = 10000,2000,'development-replay',SOURCE
    dest = campaign.RUNS/args.name/'manifest.json'
    if dest.exists():
        jobs,master=inputs()
        previous=campaign.read(dest)
        if (previous['jobs']!=jobs or previous['process_master']!=master or
                previous['source_manifest_sha256']!=SOURCE_SHA or previous['source_assignment_sha256']!=ASSIGNED_SHA):
            raise ValueError('Existing run has different process or game inputs')
    bind(campaign.execute,environment=environment,new_manifest=registration,worker=audited.worker)(args)

if __name__=='__main__':
    main()
