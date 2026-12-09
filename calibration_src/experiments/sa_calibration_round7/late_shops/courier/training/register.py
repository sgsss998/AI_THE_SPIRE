from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....seven_runner import register as prior
from . import campaign,gate
seal=bind(prior.seal,runner=campaign,wide_gate=gate)
def jobs(count,history,natives,salt):return campaign.process_jobs(prior.make_jobs(count,history,natives,salt),'frozen-process|'+salt)
register=bind(prior.register,runner=campaign,wide_gate=gate,make_jobs=jobs)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('mode',choices=('seal','register'))
    for n in ('suite','freeze','dossier','release','mapping','folder'):p.add_argument('--'+n,type=Path,required=n in ('suite','freeze'))
    p.add_argument('--commit');p.add_argument('--cap',type=int,default=2000);a=p.parse_args();root=prior.campaign.HERE.parents[1]
    if a.mode=='seal':
        if not all((a.dossier,a.release,a.commit,a.mapping)):p.error('Missing freeze evidence')
        seal(root,a.suite,a.dossier,a.release,a.commit,a.mapping,a.freeze)
    else:
        if not a.folder:p.error('Separate acceptance folder required')
        register(root,a.suite,a.freeze,a.folder,a.cap)
