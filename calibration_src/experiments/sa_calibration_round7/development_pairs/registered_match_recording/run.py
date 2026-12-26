"""Preserve a stopped blank-seed original and retry in a separate seeded profile."""
import argparse
import json
import shutil
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native import collect_fresh as collect,known_probe,development_start as fresh
from ...background_native.offscreen_probe import ROOT,compile_sources,digest
from ..registered_rooms_and_boss_gifts import edition
from ..registered_rewards_and_guardian.originals import suite
from ..registered_emerald_comparison.archive import archive
from . import policy

HERE=Path(__file__).resolve().parent

def owned(dest,declaration,transform=None):
    text=(collect.HERE/'fresh_peer.py').read_text()
    at="                if ident in recent and ui not in"
    assert text.count(at)==1
    rules=Path(policy.__file__).read_text().replace('def choose(raw,legal):','def match_choice(raw,legal):')
    text=text.replace('def main(root):',rules+'\n\ndef main(root):')
    text=text.replace('recent=[];session=', 'recent=[];probes={};session=')
    text=text.replace(at,"""                if ident in recent:
                    alternative=match_choice(raw,legal)
                    if alternative is not None:
                        place=(g['floor'],g.get('act'))
                        probes[place]=probes.get(place,0)+1
                        if probes[place]>10:raise ValueError('Original minigame exceeded five pairs')
                        aid=alternative;act=tools[0].from_id(aid);cmd=act.to_command();key=None
                        if cmd!='choose '+str(aid-110):raise ValueError('Unexpected card coordinate')
                        reason='reveal an untried Match and Keep card'
                        ident=(snapshot['decision_hash'],aid)
""" + at)
    if transform is not None:
        text=transform(text)
    with TemporaryDirectory() as d:
        root=Path(d);(root/'fresh_peer.py').write_text(text);shutil.copyfile(collect.HERE/'hand_wire.py',root/'hand_wire.py')
        return bind(collect.collect_owned,HERE=root)(dest,declaration)

def fresh_game(n):
    test=suite(edition,Path(edition.__file__).resolve().parent)
    recorder=SimpleNamespace(**dict(vars(collect),worker=bind(collect.worker,collect_owned=owned)))
    dev=SimpleNamespace(**dict(vars(fresh),run=bind(fresh.run,collect=recorder)))
    result=bind(test.record,fresh=dev)(n)
    archive(n);test.run(n)
    print('original',n,result['native_steps'],result['paired'],flush=True)

def retry(attempt='match01',transform=None):
    name='random18';folder=fresh.HERE/'development'/name;initial=folder/'recording'
    old=json.loads((initial/'AUTOSAVE_SEED.json').read_bytes());stop=json.loads((initial/'RESULT.json').read_bytes())
    assert not old['seed_set'] and stop['actions']==39 and 'Repeated native decision' in stop['cause']
    seed=old['seed'];dest=folder/attempt;dest.mkdir(exist_ok=False)
    def display(temp,key):
        assert key==name
        java,props,cp=compile_sources(temp,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        out=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],text=True)
        first,visible,last=out.strip().split('=');assert first==last==str(seed)
        return visible
    freeze,inventory=folder/'development-edition.json',folder/'prior-seeds.json'
    decl=dict(freeze=str(freeze),freeze_sha256=digest(freeze),seed_inventory=str(inventory),seed_inventory_sha256=digest(inventory),
              seed_argument='previous blank-seed original',development_archive=name,launch_id=str(uuid4()),begun=time.time(),
              initial_trace=digest(initial/'ACTIONS.jsonl'),first_stop=stop['cause'])
    collect.write_json(dest/'START_INPUT.json',decl)
    with patch.dict(known_probe.ARCHIVES,{name:(0,seed,decl['initial_trace'])}),patch.object(known_probe,'instructions',display):
        status=owned(dest,decl,transform)
    print(name,'seeded_retry',status,flush=True)

if __name__=='__main__':
    import sys
    if sys.argv[1]=='slimes':
        from .slime_targets import transform
        retry('slimes02',transform)
    elif sys.argv[1]=='retry':retry()
    else:fresh_game(int(sys.argv[1]))
