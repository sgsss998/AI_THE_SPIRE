from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original
MORE={4568:(),6058:(21,)}
def run(i):
    root=original.HERE/'extended';root.mkdir(exist_ok=True)
    return bind(original.run,HERE=root,STEPS={i:(*original.STEPS[i],*MORE[i],170)})(i)
if __name__=='__main__':
    import sys
    for k in sys.argv[1:]:run(int(k))
