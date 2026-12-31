"""Replay random03 from the original game's Neow opening and branch at its first shop."""
import gzip
import json
import shutil
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign
from ...background_native import collect_fresh as collect, known_probe, development_start
from ...background_native.offscreen_probe import digest
from ..card_instances_fresh import prefix

HERE=Path(__file__).resolve().parent
SOURCE=development_start.HERE/'development/random03/recording'

def run(slot):
    if slot not in (0,1):
        raise ValueError('Expected an occupied physical slot')
    old=prefix.journal(SOURCE/'ACTIONS.jsonl')
    original=campaign.read(SOURCE/'SEED.json')
    seed=original['seed']
    label='natural-shop-discard'
    def install(src,dest):
        if Path(src).name=='fresh_peer.py':
            target=Path(dest)
            target.with_name('drop_slot').write_text(str(slot))
            shutil.copyfile(src,target.with_name('original_peer.py'))
            src=HERE/'peer.py'
        return shutil.copyfile(src,dest)
    root=SOURCE.parent
    freeze=root/'development-edition.json'
    inventory=root/'prior-seeds.json'
    declaration=dict(freeze=str(freeze),seed_inventory=str(inventory),freeze_sha256=digest(freeze),
        seed_inventory_sha256=digest(inventory),seed_argument='recorded original random03',development_archive=label,
        launch_id=str(uuid4()),begun=time.time())
    recorder=bind(collect.collect_owned,shutil=SimpleNamespace(copyfile=install))
    def show(temp,tag):
        from ...background_native.offscreen_probe import ROOT,compile_sources
        import subprocess
        java,props,cp=compile_sources(temp,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        a,text,b=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],text=True).strip().split('=')
        assert int(a)==int(b)==seed
        return text
    with TemporaryDirectory(prefix='r7-real-shop-discard-',dir='/private/tmp') as tmp:
        out=Path(tmp)
        with patch.dict(known_probe.ARCHIVES,{label:(0,seed,digest(SOURCE/'ACTIONS.jsonl'))}),patch.object(known_probe,'instructions',show):
            status=recorder(out,declaration)
        if status!='target_branch_settled':
            raise ValueError((status,campaign.read(out/'PEER_RESULT.json')))
        rows=prefix.journal(out/'ACTIONS.jsonl')
        start=next(i for i,x in enumerate(rows) if x['reason']=='fill belt')
        assert [r['reason'] for r in rows[start:]]==['fill belt','drop tested slot','buy after discard']
        assert start==32
        forward,reverse={},{}
        for prior,now in zip(old[:start+1],rows[:start+1]):
            phases=['before']
            if now['index']<=start:
                assert (prior['aid'],prior['command'])==(now['aid'],now['command'])
                phases.append('after')
            for k in phases:
                a,b=prior[k]['raw'],now[k]['raw']
                assert prefix.consistent(a['game_state'],b['game_state'],forward,reverse) is None
                assert set(a['available_commands'])==set(b['available_commands'])
        fill,drop,pay=rows[start:]
        before=drop['before']['raw']['game_state']
        after=drop['after']['raw']['game_state']
        assert before['gold']==after['gold']==213 and before['screen_state']==after['screen_state']
        assert before['current_hp']==after['current_hp'] and before['deck']==after['deck'] and before['relics']==after['relics']
        belt=[b['id'] for b in before['potions']]
        expected=belt[:];expected[slot]='Potion Slot'
        assert [b['id'] for b in after['potions']]==expected
        final=pay['after']['raw']['game_state']
        expected[slot]='Weak Potion'
        assert [b['id'] for b in final['potions']]==expected and final['gold']==157
        assert len(before['screen_state']['potions'])==2 and len(final['screen_state']['potions'])==1
        archive=HERE/f'original-slot-{slot}.jsonl.gz'
        archive.write_bytes(gzip.compress((out/'ACTIONS.jsonl').read_bytes(),mtime=0))
        campaign.write(HERE/f'ORIGINAL_{slot}.json',dict(original=declaration['original_game'],seed=seed,prefix=start,
            archive=archive.name,archive_sha256=digest(archive),full_belt=belt,discarded_slot=slot,
            gold=[fill['before']['raw']['game_state']['gold'],before['gold'],after['gold'],final['gold']],
            same_shelf_while_discarding=before['screen_state']==after['screen_state'],final_belt=expected,
            commands=[r['command'] for r in rows[start:]]))
        print(slot,start,expected,final['gold'],flush=True)

if __name__=='__main__':run(int(sys.argv[1]))
