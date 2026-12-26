"""Run and replay an original blank-seed game against the same public 367/704 edition."""
import argparse
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native import development_start as fresh
from ..registered_joint_boundaries import originals as joint
from . import campaign,edition,geometry

def registered():
    current=edition.interface_signature()
    ancestor,decoded=joint.registered()
    if (edition.parent.interface_signature()!=ancestor or current.actions!=ancestor.actions
            or current.observation_dimension!=ancestor.observation_dimension):
        raise ValueError('The original comparator needs the registered public game layout')
    return current,decoded

base=bind(joint.base,registered=registered)
build=bind(joint.previous.build,registered=registered,geometry=geometry,base=base)
compare=bind(joint.previous.run,registered=registered,edition=edition,geometry=geometry,build=build)
run=bind(joint.run,compare=compare,campaign=campaign,edition=edition)

def record(number):
    def adjudicate(folder,name,historical):
        if name!=edition.__name__ or historical or folder.parent.name!=f'random{number:02}':
            raise ValueError('Fresh original and requested edition must match')
        return compare(folder,number)
    evaluator=SimpleNamespace(adjudicate=adjudicate,read=fresh.adjudicate.read)
    return bind(fresh.run,adjudicate=evaluator)(edition.__name__,f'random{number:02}')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=('record','compare'))
    parser.add_argument('index',type=int)
    args=parser.parse_args()
    if args.operation=='record':record(args.index)
    run(args.index)
