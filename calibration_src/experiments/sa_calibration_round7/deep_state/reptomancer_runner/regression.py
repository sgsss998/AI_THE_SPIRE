from argparse import ArgumentParser
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...seven_runner import regression as parent
from . import geometry
_play=bind(parent.replay,geometry=geometry)
def replay(task):return _play(task)
run=bind(parent.run,replay=replay)
if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('--edition',required=True);parser.add_argument('--workers',type=int,default=4,choices=range(1,17))
    args=parser.parse_args();run(args.edition,args.workers)
