"""Test a real registered fixed row and reject the previous width on the new acceptance gate."""
from pathlib import Path
from importlib import import_module
from dataclasses import replace
from . import campaign,fixed,acceptance,geometry
from experiments.sa_calibration_round7.ordinary_pairs.reward_inventory.map_return.integration import edition as previous
P=Path(__file__).resolve().parent
def run(name,output):
    r=fixed.old.legacy.original
    historic=r.read(r.PARENT/'regression/RESULT.json')['records']
    location=r.HERE/'regression'/previous.parent.interface_signature().state_sha256/'process-manifest.json'
    assert r.sha(location)=='d6edc4c023b74c8b6368aecdb6145ad2285cbe31962e2ad9be7449f17269726d'
    job=r.read(location)['jobs'][0]
    index,row=fixed.fixed_play((name,historic[0],job));assert index==0 and row['repeat']['matched']
    report=campaign.environment(name);sig=import_module(name).interface_signature()
    with geometry.for_runtime(import_module(name)):
        shape=geometry.describe(sig)
        try:acceptance.episode({},job,replace(shape,width=3446))
        except (AssertionError,ValueError,RuntimeError):pass
        else:raise AssertionError('Incorrect width accepted')
    r.write(output,dict(edition=name,interface=sig.metadata(),fixed_seed=row['seed'],fixed_reason=row['reason'],
          fixed_actions=len(row['actions']),repeat=row['repeat'],runner_sources=report['runner_sources'],
          previous_width_rejected=True,full_registration_terminal_count=704))
    print('Fixed 704 registered seed',row['seed'],row['reason'],len(row['actions']),flush=True)
if __name__=='__main__':
    from argparse import ArgumentParser
    a=ArgumentParser();a.add_argument('--edition',default=campaign.DEFAULT);a.add_argument('--output',required=True,type=Path);v=a.parse_args()
    if v.output.exists():a.error('Choose a new file')
    run(v.edition,v.output)
