"""Retry an archived blank-seed original in a separate profile with its seed supplied explicitly."""
import json
import subprocess
import time
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native import collect_fresh as collect,known_probe,development_start
from ...background_native.offscreen_probe import ROOT,compile_sources,digest
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import full
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import native_compare
from . import observer

def run(capture='random08',attempt='charm01'):
    folder=development_start.HERE/'development'/capture
    original=folder/'recording'
    seed=json.loads((original/'AUTOSAVE_SEED.json').read_text())
    assert seed['seed_set'] is False and json.loads((original/'SEED.json').read_text())['seed']==seed['seed']
    dest=folder/attempt
    dest.mkdir(exist_ok=False)
    freeze,inventory=folder/'development-edition.json',folder/'prior-seeds.json'
    assert json.loads(freeze.read_text())['edition']==full.__name__
    def display(temp,key):
        assert key==capture
        java,props,classpath=compile_sources(temp,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        result=subprocess.check_output([java,*props,'-cp',classpath,'SeedRoundTrip',str(seed['seed'])],text=True)
        a,name,b=result.strip().split('=')
        assert a==b==str(seed['seed'])
        return name
    declaration=dict(freeze=str(freeze),freeze_sha256=digest(freeze),seed_inventory=str(inventory),seed_inventory_sha256=digest(inventory),
                     seed_argument='previous blank-seed original',development_archive=capture,launch_id=str(uuid4()),begun=time.time(),
                     first_original=digest(original/'ACTIONS.jsonl'),source_seed_receipt=digest(original/'AUTOSAVE_SEED.json'),
                     observer_source_sha256={name:digest(observer.HERE/name) for name in ('observer.py','CharmReceipt.java','retry.py')})
    collect.write_json(dest/'START_INPUT.json',declaration)
    recorder=bind(collect.collect_owned,menu_probe=SimpleNamespace(stage=observer.stage))
    with patch.dict(known_probe.ARCHIVES,{capture:(0,seed['seed'],declaration['first_original'])}),patch.object(known_probe,'instructions',display):
        status=recorder(dest,declaration)
    if status!='natural_terminal':
        print(status,flush=True)
        return
    report=native_compare.adjudicate(dest,full.__name__,True)
    collect.write_json(dest/'COMPARISON.json',report)
    print(report['original_inputs'],report['checked_original_inputs'],report['first_problem'],flush=True)

if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
