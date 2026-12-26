"""Reach the original floor from Neow, check all 133 prior commands and states, then claim the bowl."""
import gzip,json,shutil,subprocess,time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native import collect_fresh as collect,known_probe,development_start
from ...background_native.offscreen_probe import ROOT,compile_sources,digest
from ..card_instances_fresh import observer,prefix
from ... import campaign
HERE=Path(__file__).resolve().parent
ORIGINAL=development_start.HERE/'development/random08/charm01'

def run():
    old=prefix.journal(ORIGINAL/'ACTIONS.jsonl')
    key=campaign.read(ORIGINAL/'SEED.json')['seed']
    def display(temp,tag):
        java,props,cp=compile_sources(temp,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        unsigned,name,signed=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',str(key)],text=True).strip().split('=')
        assert int(signed)==key;return name
    def copyfile(src,dst):
        if Path(src).name=='fresh_peer.py':
            shutil.copyfile(src,Path(dst).with_name('original_peer.py'));src=HERE/'peer.py'
        return shutil.copyfile(src,dst)
    base=ORIGINAL.parent;f=base/'development-edition.json';inv=base/'prior-seeds.json'
    decl=dict(freeze=str(f.resolve()),seed_inventory=str(inv.resolve()),freeze_sha256=digest(f),seed_inventory_sha256=digest(inv),
        seed_argument='recorded random08 development seed',development_archive='bowl-verification',launch_id=str(uuid4()),begun=time.time())
    recorder=bind(collect.collect_owned,menu_probe=SimpleNamespace(stage=observer.stage),shutil=SimpleNamespace(copyfile=copyfile))
    with TemporaryDirectory(prefix='r7-bowl-real-branch-',dir='/private/tmp') as temp:
        out=Path(temp)
        with patch.dict(known_probe.ARCHIVES,{'bowl-verification':(0,key,digest(ORIGINAL/'ACTIONS.jsonl'))}),patch.object(known_probe,'instructions',display):
            status=recorder(out,decl)
        assert status=='target_branch_settled',status
        new=prefix.journal(out/'ACTIONS.jsonl');old_sample=old[len(new)-1];change=new[-1]
        mapping={};reverse={}
        for n,(x,y) in enumerate(zip(old,new)):
            assert x['index']==y['index']==n+1
            if n<len(new)-1:assert (x['aid'],x['command'])==(y['aid'],y['command'])
            for phase in ('before','after') if n<len(new)-1 else ('before',):
                left=x[phase]['raw'];right=y[phase]['raw']
                mismatch=prefix.consistent(left['game_state'],right['game_state'],mapping,reverse)
                assert mismatch is None,(n,phase,mismatch)
                assert set(left['available_commands'])==set(right['available_commands'])
        g=change['before']['raw']['game_state'];w=change['after']['raw']['game_state']
        assert old_sample['command']!=change['command'] and g['choice_list'][change['aid']-110]=='bowl'
        assert w['screen_type']=='COMBAT_REWARD' and not w['screen_state']['rewards']
        assert w['current_hp']==g['current_hp']+2 and w['max_hp']==g['max_hp']+2
        assert all(g[k]==w[k] for k in ('deck','gold','relics','potions'))
        receipt=dict(branch=change,prefix=len(new)-1,compared_fields='entire original game_state and available command set at every prior decision',matched_card_uuids=len(mapping),original=digest(ORIGINAL/'ACTIONS.jsonl'),
                 version=decl['original_game'],observer=digest(observer.HERE/'CharmReceipt.java'),journal=digest(out/'ACTIONS.jsonl'),wire=digest(out/'wire.jsonl'),peer=digest(HERE/'peer.py'))
        archive=HERE/'NATIVE_FORK.jsonl.gz'
        archive.write_bytes(gzip.compress((out/'ACTIONS.jsonl').read_bytes(),mtime=0))
        receipt.update(archive=archive.name,archive_sha256=campaign.sha(archive))
        campaign.write(HERE/'LIVE_BRANCH.json',receipt);print(len(new),change['command'],g['current_hp'],w['current_hp'],g['max_hp'],w['max_hp'],flush=True)
if __name__=='__main__':run()
