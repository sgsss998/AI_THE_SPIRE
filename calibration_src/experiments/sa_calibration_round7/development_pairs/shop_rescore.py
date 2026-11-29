"""Rescore the first mixed-policy failures using the signed shop strategy."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import rescore, shop_campaign

def work(item):
    return bind(rescore.work, runner=shop_campaign)(item)

run = bind(rescore.run, runner=shop_campaign, work=work)

if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('base')
    p.add_argument('shards', type=int)
    p.add_argument('edition')
    p.add_argument('dest', type=Path)
    p.add_argument('--workers', type=int, default=2)
    args = p.parse_args()
    run(args.base, args.shards, args.edition, args.dest, args.workers)
