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
    archive=ROOT/'native_runtime/compact_fixture_r4_fungi_59'
    records=[json.loads(l) for l in (archive/'r4_death/actions.jsonl').read_text().splitlines()]
    rawfile,=archive.glob('bridge/sessions/*/raw.jsonl')
    frames={x['sequence']:x['raw'] for x in map(json.loads,rawfile.open())}
    assert records[33]['real_action']==110 and records[33]['after']==37 and frames[37]['game_state']['screen_state']['selected'][0]['id']=='AscendersBane'
    with tempfile.TemporaryDirectory(prefix='r7-private-swift59-',dir='/private/tmp') as folder:
        root=Path(folder);game,args=menu_probe.stage(root)
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.handinput.enable=true']
        jar='CompactNativeHandInput.jar'
        shutil.copyfile(archive/'game/mods'/jar,game/'mods'/jar);args.append('mods/'+jar)
        for path,meta in json.loads((archive/'target.json').read_text())['initial_preferences'].items():
            if digest(game/path)!=meta['initial_sha256']:
                assert digest(Path(meta['source']))==meta['initial_sha256'];shutil.copyfile(meta['source'],game/path)
        jobs=[dict(index=i,before=compact(frames[r['before']]),aid=r['real_action'],command=r['command']) for i,r in enumerate(records[:34])]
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
        result.update(jar=digest(archive/'game/desktop-1.0.jar'),hand_receiver=digest(game/'mods'/jar),prefix_journal=digest(archive/'r4_death/actions.jsonl'),development=True,seed=59,source='retail offscreen private process',log_sha256=digest(root/'log'))
        if result.get('status')!='settled':(HERE/'NATIVE_DIAG.json').write_text(json.dumps(result,indent=2)+'\n');raise RuntimeError((result.get('index'),result.get('status'),(root/'log').read_text(errors='replace')[-400:]))
        a,b,c=result['potion'];assert a['physical_selected']==b['physical_selected'] and len(a['physical_selected'])==1
        assert b['state']['monsters']==a['state']['monsters'] and b['state']['energy']==a['state']['energy'] and b['state']['hp']==a['state']['hp']
        assert c['state']['screen']=='NONE' and b['physical_selected'][0][0] in c['discard_uuids']
        inhand={x[0] for x in b['actual_hand']};added=[x for x in c['actual_hand'] if x[0] not in inhand]
        assert len(added)==3 and len(c['actual_hand'])==len(b['actual_hand'])+3
        assert b['actual_hand']==a['actual_hand'] and b['draw_uuids']==a['draw_uuids']
        result.update(original_game_without_fixture=True,drawn_physical=added)
        (HERE/'NATIVE_SWIFT.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(result['steps']),added)
if __name__=='__main__':run()
