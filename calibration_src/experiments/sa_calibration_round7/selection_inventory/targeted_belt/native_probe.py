"""One headless original-game branch on an old seed; stop after checking the potion and Confirm."""
from pathlib import Path
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time

from ...background_native import menu_probe
from ...background_native.offscreen_probe import ROOT,digest
from .native_peer import compact
HERE=Path(__file__).resolve().parent


def run():
    archive=ROOT/'native_runtime/compact_fixture_hand_potion193_seed15'
    records=[json.loads(l) for l in (archive/'hand_audit/commands.jsonl').read_text().splitlines()]
    assert len(records)==64 and records[59]['aid']==111 and records[60]['aid']==179 and records[62]['aid']==105
    with tempfile.TemporaryDirectory(prefix='r7-private-potion15-',dir='/private/tmp') as folder:
        root=Path(folder);game,args=menu_probe.stage(root)
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.handinput.enable=true']
        from ...background_native.offscreen_probe import compile_sources
        import zipfile
        dest=root/'fixtures';dest.mkdir();compile_sources(dest,HERE/'FixtureHandPotions.java')
        metadata=dict(modid='r7handpotionsfixture',name='R7 Held Potions Fixture',version='1.0.0',author_list=['R7'],description='Replace just two slots in a controlled old-seed hand.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])
        with zipfile.ZipFile(game/'mods/R7HandPotionsFixture.jar','w') as f:
            f.writestr('ModTheSpire.json',json.dumps(metadata))
            for c in dest.rglob('*.class'):f.write(c,c.relative_to(dest))
        args.insert(1,'-Dspire.r7.handFixture=true');args.append('mods/R7HandPotionsFixture.jar')
        jar='CompactNativeHandInput.jar'
        shutil.copyfile(archive/'game/mods'/jar,game/'mods'/jar);args.append('mods/'+jar)
        for path,meta in json.loads((archive/'target.json').read_text())['initial_preferences'].items():
            if digest(game/path)!=meta['initial_sha256']:
                assert digest(Path(meta['source']))==meta['initial_sha256'];shutil.copyfile(meta['source'],game/path)
        jobs=[dict(index=i,before=compact(r['before']['raw']),aid=r['aid'],command=r['command']) for i,r in enumerate(records[:60])]
        (root/'inputs.json').write_text(json.dumps(jobs));shutil.copyfile(HERE/'native_peer.py',root/'peer.py')
        with (root/'log').open('w') as stream:
            proc=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True,
                env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            start=time.monotonic();result={}
            try:
                while proc.poll() is None and time.monotonic()-start<390:
                    if (root/'p.json').exists():
                        result=json.loads((root/'p.json').read_text())
                        if result['status']!='running':break
                    if (game/'communication_mod_errors.log').exists():
                        err=(game/'communication_mod_errors.log').read_text(errors='replace')
                        if 'Traceback' in err:raise RuntimeError(err[-2300:])
                    time.sleep(.5)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        result.update(jar=digest(archive/'game/desktop-1.0.jar'),hand_receiver=digest(game/'mods'/jar),prefix_journal=digest(archive/'hand_audit/commands.jsonl'),development=True,seed=15,source='retail offscreen private process',log_sha256=digest(root/'log'))
        if result.get('status')!='settled':(HERE/'NATIVE_DIAG.json').write_text(json.dumps(result,indent=2)+'\n');raise RuntimeError((result.get('index'),result.get('status'),(root/'log').read_text(errors='replace')[-400:]))
        a,b,c,d=result['potion']
        assert a['physical_selected']==b['physical_selected']==c['physical_selected'] and len(a['physical_selected'])==1
        assert a['state']['monsters']==b['state']['monsters']==c['state']['monsters'] and a['powers']==b['powers']==c['powers']
        assert all(p['can_discard'] and p['can_use'] and p['requires_target'] for p in a['potion_slots'])
        assert d['state']['screen']=='NONE' and a['physical_selected'][0][0] in d['discard_uuids']
        old=dict(a['powers'][0]);new=dict(d['powers'][0])
        assert all(new[x]==3+old.get(x,0) for x in ('Weakened','Vulnerable')), (old,new)
        result.update(fixture=True,fixture_inventory=['Weak Potion','FearPotion'],fixture_code=digest(HERE/'FixtureHandPotions.java'),fixture_mode='Only 2 belt slots changed once in historical seed 15, after 60 inputs. Original cards, monster, powers, commands, RNG and gameplay unchanged.')
        (HERE/'NATIVE.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(result['steps']),old,new)
if __name__=='__main__':run()
