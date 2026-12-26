from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import paired,original
from .extended import MORE

def run(i):
    h=original.HERE/'ordered'
    opts=SimpleNamespace(**dict(vars(original),HERE=h,STEPS={i:original.STEPS[i]+MORE.get(i,())}))
    bind(paired.run,original=opts)(i)

if __name__=='__main__':
    import sys
    for value in sys.argv[1:]:run(int(value))
