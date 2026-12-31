from types import SimpleNamespace
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_split_discard import natural as previous
from . import original,candidate

def record(i):
    _,path,_,_=original.origin(i)
    return path,original.read_packed(path)
run=bind(previous.run,candidate=candidate,source=SimpleNamespace(record=record,HERE=original.HERE,roster=original.capture))
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):run(i)
