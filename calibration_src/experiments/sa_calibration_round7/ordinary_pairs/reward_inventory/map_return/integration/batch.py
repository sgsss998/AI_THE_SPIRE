"""Development only. Reuse the exact v76 game seeds, policies and registered process words."""
from argparse import ArgumentParser
from copy import deepcopy
from datetime import datetime,timezone
from importlib import import_module
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .....late_shops.courier.training import campaign as old
from ..... import campaign
from ... import candidate as narrow
from .. import candidate as maps
from . import edition,geometry,runner

HERE=Path(__file__).resolve().parent
DEFAULT=edition.__name__
SOURCE='discovery-courier-200-v76'
SOURCE_HASH='c39f5bf97211698c727254181346f7a6879f42ee59cab91131ca0d40aefe0d06'

def environment(name):
    module=import_module(name)
    with geometry.for_runtime(module):geometry.describe(module.interface_signature())
    parent=getattr(module,'map_return_parent',edition.parent)
    evidence=old.environment(parent.__name__)
    evidence['entry']=name;evidence['interface']=module.interface_signature().metadata()
    for file in [*(HERE/f for f in ('edition.py','compose.py','geometry.py','runner.py','batch.py','fixed.py','compare.py')),
                 *(campaign.HERE/p for p in (*narrow.SOURCES,*maps.SOURCES))]:
        evidence['runner_sources'][str(file.relative_to(campaign.HERE))]=campaign.sha(file)
    for entry in (module,parent):
        file=Path(entry.__file__).resolve()
        evidence['runner_sources'][str(file.relative_to(campaign.HERE.resolve()))]=campaign.sha(file)
    evidence['policy_revision']+=', reversible Cauldron; six trailing state fields; v76 process words replayed'
    return evidence


def manifest(folder,count,cap,env,purpose,replay):
    if purpose!='development-replay':raise ValueError('Use development game seeds')
    src=campaign.RUNS/replay/'manifest.json'
    if campaign.sha(src)!=SOURCE_HASH:raise ValueError('Wrong signed V76 cohort')
    d=campaign.read(src)
    if d['purpose']!='development-replay' or d['environment']['interface']!=edition.parent.interface_signature().metadata() or not 1<=count<=len(d['jobs']):
        raise ValueError('Required a matching v76 discovery registration')
    jobs=deepcopy(d['jobs'][:count])
    if jobs!=old.process_jobs(jobs,d['process_master']):raise ValueError('Source words are not registered to these games')
    data=dict(created=datetime.now(timezone.utc).isoformat(),purpose=purpose,cap=cap,replay_cohort=replay,environment=env,jobs=jobs,process_master=d['process_master'],
              source_manifest_sha256=campaign.sha(src),verification='same development seeds, policies and process words as v76; repeated per episode')
    campaign.write(folder/'manifest.json',data)
    return data


def main():
    cli=ArgumentParser(description=__doc__);cli.add_argument('name');cli.add_argument('--edition',default=DEFAULT)
    cli.add_argument('--count',type=int,default=200);cli.add_argument('--cap',type=int,default=2000)
    cli.add_argument('--workers',type=int,default=2,choices=range(1,17));cli.add_argument('--replay-cohort',default=SOURCE);a=cli.parse_args()
    if not all(v.replace('-','').isalnum() for v in (a.name,a.replay_cohort)) or a.name==a.replay_cohort or min(a.cap,a.count)<1:cli.error('Separate development output name required')
    a.purpose='development-replay'
    saved=campaign.RUNS/a.name/'manifest.json'
    if saved.exists():
        ref=campaign.RUNS/a.replay_cohort/'manifest.json'
        if campaign.sha(ref)!=SOURCE_HASH:raise ValueError('Wrong signed V76 pre-registration')
        recorded=campaign.read(ref);resumed=campaign.read(saved)
        if (resumed['source_manifest_sha256']!=SOURCE_HASH or resumed['process_master']!=recorded['process_master']
                or resumed['jobs']!=recorded['jobs'][:a.count]):
            raise ValueError('Saved seeds, policies or original process inputs changed')
    return bind(campaign.execute,environment=environment,worker=runner.worker,new_manifest=manifest)(a)
if __name__=='__main__':main()
