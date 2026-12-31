"""Use the game's seeded start command with its normal launch profile and keep every observed step."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import gzip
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
from ....background_native import collect_fresh as collect,development_start,known_probe
from ....background_native.offscreen_probe import ROOT,compile_sources,digest
from ...joint_reward_stops.source import HERE,campaign

def run(src=None):
    if src is None:src=HERE/'ELITE_PREFIX.json'
    destination=src.parent
    plan=campaign.read(src);seed=plan['seed'];label='cohort-1026-original'
    archive=development_start.HERE/'development/random10'
    freeze=archive/'development-edition.json'
    inventory=archive/'prior-seeds.json'
    with TemporaryDirectory(prefix='r7-1026-original-',dir='/private/tmp') as tmp:
        outer=Path(tmp);staging=outer/'staged';staging.mkdir();out=outer/'data';out.mkdir()
        shutil.copyfile(HERE/'elite_peer.py',staging/'fresh_peer.py')
        shutil.copyfile(collect.HERE/'hand_wire.py',staging/'hand_wire.py')
        def stage(root):
            game,args=collect.menu_probe.stage(root)
            original=(collect.HERE/'fresh_peer.py').read_text()
            check="and (ui,aid)!=('SHOP_SCREEN',178)"
            assert original.count(check)==1
            # This registered action list intentionally reenters the same shop.
            (root/'original_peer.py').write_text(original.replace(check,"and (ui,aid) not in (('SHOP_SCREEN',178),('SHOP_ROOM',110))"))
            return game,args
        def display(root,name):
            java,props,cp=compile_sources(root,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
            a,b,c=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],text=True).strip().split('=')
            assert int(a)==int(c)==seed
            return b
        declaration=dict(freeze=str(freeze),seed_inventory=str(inventory),freeze_sha256=digest(freeze),seed_inventory_sha256=digest(inventory),
            seed_argument='registered development seed #1026',development_archive=label,launch_id=str(uuid4()),begun=time.time())
        collector=bind(collect.collect_owned,HERE=staging,menu_probe=SimpleNamespace(stage=stage))
        with patch.dict(known_probe.ARCHIVES,{label:(0,seed,digest(src))}),patch.object(known_probe,'instructions',display):
            from .driver import respond
            exchange=out/'exchange';exchange.mkdir()
            stop=Event()
            with ThreadPoolExecutor(max_workers=1) as pool:
                worker=pool.submit(respond,exchange,plan,stop)
                try:status=collector(out,declaration)
                finally:
                    stop.set()
                    worker.result()
        result=campaign.read(out/'PEER_RESULT.json')
        if status=='natural_terminal':
            journal=[json.loads(line) for line in (out/'ACTIONS.jsonl').read_text().splitlines()]
            from .controls import seal_exchange
            seal_exchange(exchange,destination/'CONTROL_CANDIDATES.json.gz',journal)
            real=result['terminal'];g=real['raw']['game_state']
            result.update(matched_actions=len(journal),terminal_screen=g['screen_type'],won=g['screen_state'].get('victory'),floor=g['floor'],hp=g['current_hp'])
            assert journal and journal[-1]['after']['raw_hash']==real['raw_hash'] and g['screen_type']=='GAME_OVER'
            result['complete_registered_route']=len(journal)==len(plan['rows'])
        if status not in ('natural_terminal','first_original_difference','unbound_original_control','registered_route_ended','unsupported_or_error','unconfirmed_native_input'):
            raise ValueError((result,(out/'peer-errors.log').read_text(errors='replace')[-1000:] if (out/'peer-errors.log').exists() else ''))
        logs={}
        for n in ('ACTIONS.jsonl','wire.jsonl','packets.jsonl'):
            if (out/n).is_file():
                f=destination/('ELITE_NATURAL_'+n+'.gz');f.write_bytes(gzip.compress((out/n).read_bytes(),mtime=0));logs[f.name]=digest(f)
        streams=list((out/'native_oracle').rglob('native_oracle.jsonl'))
        if len(streams)!=1:raise ValueError('Expected one original observer')
        native=destination/'ELITE_NATURAL_native.jsonl.gz'
        native.write_bytes(gzip.compress(streams[0].read_bytes(),mtime=0));logs[native.name]=digest(native)
        result.setdefault('matched_actions',len((out/'ACTIONS.jsonl').read_text().splitlines()))
        result.update(peer_sha256=declaration['peer_sha256'],controller_sha256=digest(Path(__file__).with_name('driver.py')),original_launch=declaration['launch_id'],renderer=declaration['offscreen_game'],seed=seed,source=declaration['original_game'],simulation_prefix=digest(src),files=logs)
        campaign.write(destination/'ELITE_NATURAL.json',result)
        print(seed,status,result['matched_actions'],str(result.get('fields') or result.get('options'))[:280],flush=True)
if __name__=='__main__':run()
