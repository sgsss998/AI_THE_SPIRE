"""Replay a published development cohort with the same policy and both independent random states."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from pathlib import Path

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import campaign as files
from ..late_shops.courier.training import campaign as runtime


def register(folder, count, cap, env, purpose, replay):
    path=files.RUNS/replay/'manifest.json'
    baseline=files.read(path)
    if (purpose!='development-replay' or baseline.get('purpose')=='acceptance' or
            not 0<count<=len(baseline['jobs']) or cap!=baseline['cap']):
        raise ValueError('Paired development needs a matching baseline and decision limit')
    jobs=baseline['jobs'][:count]
    if any(job['index']!=i or 'process_rng' not in job for i,job in enumerate(jobs)):
        raise ValueError('The comparator never registered an independent process for this game')
    result=dict(created=datetime.now(timezone.utc).isoformat(),purpose=purpose,cap=cap,environment=env,
                replay_cohort=replay,source_manifest_sha256=files.sha(path),process_master=baseline.get('process_master'),
                jobs=jobs,verification='Matched game seeds, per-game process words, sound option and policies; two full traces each')
    files.write(folder/'manifest.json',result)
    return result


def main():
    cli=ArgumentParser()
    cli.add_argument('name')
    cli.add_argument('replay_cohort')
    cli.add_argument('edition')
    cli.add_argument('--count',type=int,required=True)
    cli.add_argument('--workers',type=int,default=2,choices=range(1,5))
    args=cli.parse_args()
    if not all(x.replace('-','').isalnum() for x in (args.name,args.replay_cohort)) or args.name==args.replay_cohort:
        cli.error('Invalid cohort name')
    args.cap=files.read(files.RUNS/args.replay_cohort/'manifest.json')['cap']
    args.purpose='development-replay'
    execute=bind(files.execute,new_manifest=register,environment=runtime.environment,worker=runtime.worker)
    execute(args)


if __name__=='__main__':
    main()
