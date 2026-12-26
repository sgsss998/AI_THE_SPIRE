from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...native_evidence import measure as base
from .compare import adjudicate
measure=bind(base.measure,adjudicate=adjudicate)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--manifest',type=Path,required=True)
    a=p.parse_args();r=measure(a.folder,a.manifest);print(r['original_inputs'],r['first_problem'])
