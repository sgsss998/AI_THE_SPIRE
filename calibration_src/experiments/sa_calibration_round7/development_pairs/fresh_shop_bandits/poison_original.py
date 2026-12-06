"""Repeat the 89 natural opening decisions and change only the independently addressed potion target."""
import gzip
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native import known_probe
from ...background_native.offscreen_probe import ROOT,compile_sources
from ..card_instances_fresh import prefix
from .run import HERE,observer,campaign,collect,development_start,digest,native_menu

SOURCE=development_start.HERE/'development/random10/recording'

def inspect(game):
    return [dict(hp=m['current_hp'],powers={p['id']:p['amount'] for p in m['powers']}) for m in game['combat_state']['monsters']]

def run(target,after_pick=False):
    assert target in range(3)
    count=90 if after_pick else 89
    seed=campaign.read(SOURCE/'SEED.json')['seed']
    label='random10-poison-sentries'
    def stage(root):
        game,args=observer.stage(root)
        shutil.copyfile(collect.HERE/'fresh_peer.py',root/'original_peer.py')
        shutil.copyfile(native_menu.__file__,root/'native_menu.py')
        (root/'poison_target').write_text(f'{target} {count}')
        return game,args
    def display(temp,tag):
        java,props,cp=compile_sources(temp,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        a,b,c=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],text=True).strip().split('=')
        assert int(a)==int(c)==seed
        return b
    freeze=SOURCE.parent/'development-edition.json'
    inventory=SOURCE.parent/'prior-seeds.json'
    declaration=dict(freeze=str(freeze),seed_inventory=str(inventory),freeze_sha256=digest(freeze),seed_inventory_sha256=digest(inventory),
        seed_argument='recorded original random10',development_archive=label,launch_id=str(uuid4()),begun=time.time())
    with TemporaryDirectory(prefix=f'r7-poison-hand-{target}-',dir='/private/tmp') as tmp:
        root=Path(tmp);staging=root/'stage';staging.mkdir();out=root/'out';out.mkdir()
        shutil.copyfile(HERE/'poison_peer.py',staging/'fresh_peer.py')
        shutil.copyfile(collect.HERE/'hand_wire.py',staging/'hand_wire.py')
        recorder=bind(collect.collect_owned,HERE=staging,menu_probe=SimpleNamespace(stage=stage))
        with patch.dict(known_probe.ARCHIVES,{label:(0,seed,digest(SOURCE/'ACTIONS.jsonl'))}),patch.object(known_probe,'instructions',display):
            status=recorder(out,declaration)
        assert status=='target_branch_settled',(status,campaign.read(out/'PEER_RESULT.json'))
        rows=prefix.journal(out/'ACTIONS.jsonl')
        originals=prefix.journal(SOURCE/'ACTIONS.jsonl')
        forward,reverse={},{}
        for current,old in zip(rows[:count],originals[:count],strict=True):
            assert (current['aid'],current['command'])==(old['aid'],old['command'])
            for phase in ('before','after'):
                raw1,raw2=[r[phase]['raw'] for r in (current,old)]
                assert prefix.consistent(raw1['game_state'],raw2['game_state'],forward,reverse) is None
                assert set(raw1['available_commands'])==set(raw2['available_commands'])
        use=rows[count];g=use['before']['raw']['game_state']
        assert len(g['screen_state']['selected'])==int(after_pick)
        states=[inspect(g)]+[inspect(r['after']['raw']['game_state']) for r in rows[count:]]
        assert g['potions'][1]['id']=='Poison Potion'
        assert use['after']['raw']['game_state']['potions'][1]['id']=='Potion Slot'
        before,after=states[0],states[-1]
        for i in range(3):
            if i!=target:assert before[i]==after[i]
            elif i==0:assert after[i]['powers']==dict(before[i]['powers'],Poison=6)
            else:assert before[i]['powers']=={'Artifact':1} and after[i]['powers']=={}
        suffix=f'{target}-selected' if after_pick else str(target)
        archive=HERE/f'poison-target-{suffix}.jsonl.gz'
        archive.write_bytes(gzip.compress((out/'ACTIONS.jsonl').read_bytes(),mtime=0))
        proof=dict(seed=seed,original=declaration['original_game'],prefix=count,target=target,
            commands=[r['command'] for r in rows[count:]],states=states,archive=archive.name,archive_sha256=digest(archive))
        campaign.write(HERE/f'POISON_{suffix}.json',proof)
        print(target,proof['commands'],after,flush=True)

if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2:]==['selected'])
