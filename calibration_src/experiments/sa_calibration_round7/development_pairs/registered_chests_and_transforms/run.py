"""Replay the registered 367, fixed 704 and 837-action original route on this edition."""
import argparse
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_room_and_timing import run as campaign
from ..registered_rules_runner import fixed, verify_heart

NAME = __package__ + '.edition'

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('check', choices=('cohort','fixed','heart','sample'))
    parser.add_argument('--workers', type=int, choices=range(1,17), default=4)
    parser.add_argument('--indices', type=int, nargs='+')
    args = parser.parse_args()
    if args.check == 'cohort':
        print(campaign.cohort(NAME,args.workers), flush=True)
    elif args.check == 'sample':
        if not args.indices:
            parser.error('Supply the registered game indices')
        bind(campaign.sample,NAME=NAME)(args.indices)
    elif args.check == 'fixed':
        fixed(NAME,args.workers)
    else:
        verify_heart(NAME)
