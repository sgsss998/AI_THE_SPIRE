"""Run only an existing immutable 10,000-game registration with the audited wide worker."""
from argparse import ArgumentParser,Namespace
from pathlib import Path
import sqlite3,json
from contextlib import closing
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..background_native.adjudicate import validate_freeze
from . import gate,register,runtime

def run(freeze,manifest,workers):
    name=validate_freeze(freeze,manifest);files=runtime.campaign
    folder=manifest.parent.resolve()
    if manifest.name!='manifest.json' or folder.parent!=files.RUNS.resolve() or not folder.name.startswith('acceptance-'):
        raise ValueError('Expected the dedicated pre-registered acceptance directory')
    seal=gate.base.read(freeze);data=gate.base.read(manifest);register.validate_plan(data,seal,freeze)
    gate.req(data['environment']==runtime.environment(name),'Runner sources differ from the verified freeze')
    db=folder/'progress.sqlite3'
    if db.is_file():
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as saved:
            for ix,row_blob in saved.execute('SELECT idx,data FROM episodes'):
                gate.req(type(ix) is int and 0<=ix<10000,'Stored index outside registration')
                row=json.loads(row_blob);job=data['jobs'][ix]
                gate.req(row['seed']==job['seed'] and row['strategy']==job['strategy'] and runtime.receipt(row,job)==row.get('audited_process_sha256'),
                         'Stored audit checkpoint differs from the registered game')
    def missing(*args):raise ValueError('A registered holdout is required before execution')
    settings=Namespace(name=folder.name,count=10000,cap=data['cap'],purpose='acceptance',replay_cohort=None,workers=workers,edition=name)
    return bind(files.execute,new_manifest=missing,environment=runtime.environment,worker=runtime.worker)(settings)

if __name__=='__main__':
    p=ArgumentParser(description=__doc__);p.add_argument('--freeze',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--workers',type=int,choices=range(1,17),default=2);a=p.parse_args();run(a.freeze,a.manifest,a.workers)
