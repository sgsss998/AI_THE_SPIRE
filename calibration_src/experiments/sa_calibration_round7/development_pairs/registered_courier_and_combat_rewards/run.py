"""Replay identical jobs, record all witnessed sales and compare independently with the previous edition."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_combat_and_merchant_gifts import run as prior
from ..registered_courier_relic_stock import receipts
from ..registered_battle_offer_belt import receipts as offer_receipts
from . import edition

HERE=Path(__file__).resolve().parent
NAME=edition.__name__
harness=prior.harness
suite=lru_cache(bind(harness.base.common.suite.__wrapped__,build=offer_receipts.build))
historical=bind(harness.verify,check_inputs=bind(harness.base.leader.verify_row,receipts=offer_receipts))

def sources():
    records=bind(prior.sources,NAME=NAME,edition=edition)()
    files=prior.harness.base.old.previous.shared.files
    for source in (__file__,edition.__file__,prior.__file__,prior.edition.__file__,receipts.__file__,offer_receipts.__file__):
        p=Path(source).resolve()
        records[str(p.relative_to(files.HERE))]=files.sha(p)
    return records

def verify(row,shape,runtime,job):
    return historical(row,shape,runtime,job)+prior.gift_receipts.verify(row,runtime,job)+receipts.verify(row,runtime,job)

def replay(task):
    return bind(harness.base.replay,NAME=NAME,edition=edition,suite=suite,verify=verify)(task)

def run(workers,indices):
    return bind(prior.run,NAME=NAME,HERE=HERE,edition=edition,sources=sources,replay=replay)(workers,indices)

if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('check',choices=('cohort','fixed','heart','audit'))
    cli.add_argument('--workers',type=int,default=4)
    cli.add_argument('--indices',nargs='+',type=int)
    opt=cli.parse_args()
    if opt.check=='cohort':run(opt.workers,opt.indices or ())
    elif opt.check=='fixed':prior.harness.base.common.fixed(NAME,opt.workers)
    elif opt.check=='heart':prior.harness.base.common.verify_heart(NAME)
    else:prior.harness.cohort_audit.audit(edition,HERE,prior.HERE,sources(),verify)
