"""Public seal/register entry. Include the exact held-out gate and fixed-suite prover in the release mapping."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import admission,register as base,campaign
HERE=Path(__file__).resolve().parent
def needed(root):return {str((HERE/n).relative_to(root)) for n in ('publish.py','admission.py','fixed704.py','fixed_evidence.py','resume704.py','continued_caps.py')}
def seal(root,suite,dossier,release,commit,mapping,destination):
    if not needed(root)<=campaign.files.read(mapping).keys():raise ValueError('Release mapping lacks the exact process gate, registrar or fixed-suite validation')
    return bind(base.prior.seal,runner=campaign,wide_gate=SimpleNamespace(evaluate=admission.evaluate))(root,suite,dossier,release,commit,mapping,destination)
def register(root,suite,freeze,folder,cap):
    signed=campaign.files.read(freeze)['input_hashes']
    if any(signed.get(k)!=campaign.files.sha(root/k) for k in needed(root)):raise ValueError('Process admission evidence differs from freeze')
    return base.register(root,suite,freeze,folder,cap)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('mode',choices=('seal','register'))
    for n in ('suite','freeze','dossier','release','mapping','folder'):p.add_argument('--'+n,type=Path,required=n in ('suite','freeze'))
    p.add_argument('--commit');p.add_argument('--cap',type=int,default=2000);args=p.parse_args();root=campaign.files.HERE.parents[1]
    if args.mode=='seal':
        if not all((args.dossier,args.release,args.commit,args.mapping)):p.error('Missing release or freeze evidence')
        seal(root,args.suite,args.dossier,args.release,args.commit,args.mapping,args.freeze)
    else:
        if not args.folder:p.error('Held-out cohort folder required')
        register(root,args.suite,args.freeze,args.folder,args.cap)
