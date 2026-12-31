"""Verify every registered route, retaining original job and runner identities when reusing checkpoints."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from hashlib import sha256
import json
import gzip
from pathlib import Path
from ..registered_room_and_timing import run as campaign
from . import leader,findings
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind


def replay_one(name, task):
    suite=campaign.suite(name)
    run=SimpleNamespace(**dict(vars(suite.campaign),worker=partial(findings.worker,suite)))
    entry=bind(suite.replay,campaign=run)(task)
    route=task[-1]/'routes'/f'{entry["index"]:04}.json.gz'
    with gzip.open(route,'rt') as stream:
        payload=json.load(stream)
    with suite.geometry.for_runtime(suite.edition):
        shape=suite.geometry.describe(suite.edition.interface_signature())
        special=leader.verify_row(payload['row'],shape,suite.edition,task[0])
    return entry,special


def seal(name,workers):
    suite=campaign.suite(name);sig=suite.edition.interface_signature().state_sha256
    sources=campaign.runner_files(name)
    digest=sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest()
    folder=suite.campaign.HERE/'cohort'/sig/digest
    tasks=campaign.previous.batch.registered_tasks(sig,folder)
    with ProcessPoolExecutor(workers) as pool:
        results=list(pool.map(partial(replay_one,name),tasks))
    rows=[entry for entry,extra in results]
    assert len(rows)==len({row['index'] for row in rows})==367
    counts=Counter('+'.join(r['flags']) or 'clean' for r in rows)
    sup={str(k['index']):out for k,out in results if out}
    proof={p.name:suite.campaign.files.sha(p) for p in (Path(__file__),Path(leader.__file__),Path(findings.__file__),leader.ORIGINAL)}
    report=dict(signature=sig,runner=digest,runner_sources=sources,source_manifest=campaign.previous.batch.census.MANIFEST,
                entry=name,shard=0,shards=1,count=len(rows),counts=dict(counts),rows=rows,additional_target_validation=proof,
                target_evidence=sup)
    campaign.previous.batch.write_atomic(folder/'RESULT_0_of_1.json',(json.dumps(report,indent=2)+'\n').encode())
    print(dict(counts),list(sup),flush=True)

if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('edition');cli.add_argument('--workers',type=int,default=4,choices=range(1,17))
    args=cli.parse_args();seal(args.edition,args.workers)
