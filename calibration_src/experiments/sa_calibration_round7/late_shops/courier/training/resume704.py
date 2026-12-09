"""Recheck both recorded starts and public traces on disk before resuming the fixed suite."""

import argparse
import gzip
from importlib import import_module
import json

from . import campaign, fixed704, fixed_evidence


def run(edition, workers, *, home=campaign.files.HERE, execute=fixed704.main):
    directory=home/'regression'/import_module(edition).interface_signature().state_sha256
    manifest=directory/'process-manifest.json'
    found=sorted((directory/'process-checkpoints').glob('*.json.gz'))
    if found:
        plan=campaign.files.read(manifest)
        digest=campaign.files.sha(manifest)
        for file in found:
            packet=json.loads(gzip.decompress(file.read_bytes()))
            idx=packet['index']
            if type(idx) is not int or not 0<=idx<704 or file.name!=f'{idx:04d}.json.gz' or packet['registration']!=digest:
                raise ValueError('Fixed checkpoint does not bind to its registered game')
            job=plan['jobs'][idx]
            if job['index']!=idx or job['initial_words']!=campaign.words(plan['process_master'],idx):
                raise ValueError('Fixed job registration changed')
            fixed_evidence.check_row(packet['row'],job)
    execute(edition,workers)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--edition',default=campaign.DEFAULT_EDITION)
    cli.add_argument('--workers',type=int,choices=range(1,17),default=3)
    args=cli.parse_args()
    run(args.edition,args.workers)
