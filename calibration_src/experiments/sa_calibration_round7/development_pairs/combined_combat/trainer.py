"""Probe, or train only following the registered independent acceptance gate."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import trainer as parent
from . import acceptance,campaign
probe=bind(parent.probe,runtime=campaign,__package__=__package__)
train=bind(parent.train,gate=acceptance,runtime=campaign,__package__=__package__)
def cli_main():
    a=ArgumentParser();sp=a.add_subparsers(dest='mode',required=True)
    p=sp.add_parser('probe');p.add_argument('--cohort',default='discovery-courier-200-v77-audited');p.add_argument('--index',type=int,default=0);p.add_argument('--output',type=Path,required=True)
    t=sp.add_parser('train');t.add_argument('--project',type=Path,default=campaign.files.HERE.parents[1])
    for k in ('suite','dossier','freeze','manifest','release-repo','output'):t.add_argument('--'+k,type=Path,required=True)
    t.add_argument('--resume',type=Path);t.add_argument('--timesteps',type=int,required=True);t.add_argument('--process-master',required=True);t.add_argument('--policy-seed',type=int,default=0)
    v=a.parse_args()
    if v.mode=='probe':
        if v.output.exists():a.error('Choose a new receipt')
        campaign.files.write(v.output,probe(campaign.DEFAULT,v.cohort,v.index))
    else:
        if v.timesteps<=0:a.error('Use positive timesteps')
        train(v)

if __name__=="__main__":cli_main()
