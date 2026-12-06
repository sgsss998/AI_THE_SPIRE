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


def run(ordinary=False):
    archive=ROOT/'native_runtime/compact_fixture_hand_potion193_seed15'
    records=[json.loads(l) for l in (archive/'hand_audit/commands.jsonl').read_text().splitlines()]
    assert len(records)==64 and records[59]['aid']==111 and records[60]['aid']==179 and records[62]['aid']==105
    with tempfile.TemporaryDirectory(prefix='r7-private-potion15-',dir='/private/tmp') as folder:
        root=Path(folder);game,args=menu_probe.stage(root)
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.handinput.enable=true']
        from ...background_native.offscreen_probe import compile_sources
        import zipfile
        dest=root/'fixtures';dest.mkdir();compile_sources(dest,HERE/'FixtureOil.java',HERE/'OilObserver.java',HERE/'OrdinaryFixture.java')
        metadata=dict(modid='r7handpotionsfixture',name='R7 Held Snecko Oil Fixture',version='1.0.0',author_list=['R7'],description='Replace one slot in a controlled old-seed hand.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])
        with zipfile.ZipFile(game/'mods/R7HandPotionsFixture.jar','w') as f:
            f.writestr('ModTheSpire.json',json.dumps(metadata))
            for c in dest.rglob('*.class'):f.write(c,c.relative_to(dest))
        args[1:1]=['-Dspire.r7.ordinaryOil='+str(ordinary).lower(),'-Dspire.r7.oil='+str(not ordinary).lower(),'-Dspire.r7.oillog='+str(root/'oil.jsonl')];args.append('mods/R7HandPotionsFixture.jar')
        jar='CompactNativeHandInput.jar'
        shutil.copyfile(archive/'game/mods'/jar,game/'mods'/jar);args.append('mods/'+jar)
        for path,meta in json.loads((archive/'target.json').read_text())['initial_preferences'].items():
            if digest(game/path)!=meta['initial_sha256']:
                assert digest(Path(meta['source']))==meta['initial_sha256'];shutil.copyfile(meta['source'],game/path)
        jobs=[dict(index=i,before=compact(r['before']['raw']),aid=r['aid'],command=r['command']) for i,r in enumerate(records[:50 if ordinary else 60])]
        (root/'mode').write_text('ordinary' if ordinary else 'held');(root/'inputs.json').write_text(json.dumps(jobs));shutil.copyfile(HERE/'native_peer.py',root/'peer.py')
        with (root/'log').open('w') as stream:
            proc=subprocess.Popen(['/usr/bin/nice','-n','10',*args],cwd=game,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True,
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
        data=result['potion'];a=data[0];c=data[-1]
        assert a['state']['belt']==['SneckoOil','Potion Slot'] and c['state']['belt']==['Potion Slot','Potion Slot']
        if ordinary:
            assert len(data)==2 and len(c['state']['hand'])==10
        else:
            b=data[1];assert a['physical_selected']==b['physical_selected'] and len(a['physical_selected'])==1
            assert a['state']['hand']==b['state']['hand'] and a['state']['hp']==b['state']['hp'] and len(c['state']['hand'])==6
        result.update(fixture=True,fixture_inventory=a['state']['belt'],fixture_code=digest(HERE/('OrdinaryFixture.java' if ordinary else 'FixtureOil.java')),observer=digest(HERE/'OilObserver.java'),extra_controls=['third unupgraded Defend discounted to zero for the turn','advance card random stream six rolls before drinking'] if ordinary else [])
        import gzip
        suffix='_ORDINARY' if ordinary else ''
        with gzip.open(HERE/('ORIGINAL_EVENTS'+suffix+'.jsonl.gz'),'wb') as out:out.write((root/'oil.jsonl').read_bytes())
        (HERE/('ORIGINAL'+suffix+'.json')).write_text(json.dumps(result,indent=2)+'\n')
        print('settled',ordinary,len(c['state']['hand']))
if __name__=='__main__':
    import sys
    run('--ordinary' in sys.argv)
