"""Use the retained gate and registered Gym on the append-only 3446/224 model."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round7.acceptance_wide import trainer as old
from . import acceptance,campaign

probe=bind(old.probe,runtime=campaign,__package__=__package__)
train=bind(old.train,gate=acceptance,runtime=campaign,__package__=__package__)
if __name__=='__main__':
    a=ArgumentParser();sp=a.add_subparsers(dest='mode',required=True)
    p=sp.add_parser('probe');p.add_argument('--edition',default=campaign.DEFAULT);p.add_argument('--cohort',default='discovery-courier-200-v77-audited');p.add_argument('--index',type=int,default=0);p.add_argument('--output',type=Path,required=True)
    t=sp.add_parser('train');t.add_argument('--project',type=Path,default=campaign.files.HERE.parents[1])
    for k in ('suite','dossier','freeze','manifest','release-repo','output'):t.add_argument('--'+k,type=Path,required=True)
    t.add_argument('--resume',type=Path);t.add_argument('--timesteps',type=int,required=True);t.add_argument('--process-master',required=True);t.add_argument('--policy-seed',type=int,default=0)
    v=a.parse_args()
    if v.mode=='probe':
        if v.output.exists():a.error('Choose a new probe receipt')
        campaign.files.write(v.output,probe(v.edition,v.cohort,v.index))
    else:
        if v.timesteps<=0:a.error('A positive number of training steps is required')
        train(v)
