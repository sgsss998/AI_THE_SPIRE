"""Re-run the complete recorded action journal, retaining earlier comparator output."""
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_family_candidate import originals as parent,campaign,edition,geometry
from .controls import wrap

HERE=Path(__file__).resolve().parent

def compose(previous):
    methods=wrap(previous.methods)
    return parent.joint.previous.compose(SimpleNamespace(**dict(vars(previous),methods=methods)))

build=bind(parent.joint.previous.build,registered=parent.registered,geometry=geometry,base=parent.base,compose=compose)
compare=bind(parent.joint.previous.run,registered=parent.registered,edition=edition,geometry=geometry,build=build)
run=bind(parent.joint.run,compare=compare,campaign=SimpleNamespace(files=campaign.files,HERE=HERE),edition=edition)

if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]):run(i)
