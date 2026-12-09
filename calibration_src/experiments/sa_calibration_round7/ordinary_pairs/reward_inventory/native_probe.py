"""Use one private original process per branch, with the seed-15 opening and an explicitly set bottle and potion stream."""
import json,os,signal,shutil,subprocess,tempfile,time,zipfile
from pathlib import Path
from ...background_native import menu_probe
from ...background_native.offscreen_probe import ROOT,compile_sources,digest
from ..snecko.native_peer import compact
from . import context

def run(mode):
    target={'brew-reward':2000029,'brew-card':2000029,'juice':4000025,'fairy':1000045}[mode]
    baseline=context.campaign.read(context.HERE/'BASELINE.json')
    rng=next(row['rng'] for row in baseline if row['seed']==target and row['public']['page']=='COMBAT_REWARD')
    archive=ROOT/'native_runtime/compact_fixture_hand_potion193_seed15'
    journal=archive/'hand_audit/commands.jsonl';history=[json.loads(l) for l in journal.read_text().splitlines()][:18]
    assert history[-1]['after']['raw']['game_state']['floor']==1
    with tempfile.TemporaryDirectory(prefix='r7-reward-belt-',dir='/private/tmp') as td:
        root=Path(td);game,args=menu_probe.stage(root);dest=root/'fixture';dest.mkdir()
        compile_sources(dest,context.HERE/'SeededReward.java')
        with zipfile.ZipFile(game/'mods/R7RewardBelt.jar','w') as packed:
            packed.writestr('ModTheSpire.json',json.dumps(dict(modid='r7rewardbelt',name='R7 Reward Belt Fixture',version='1.0.0',author_list=['R7'],description='Controlled inventory only.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])))
            for f in dest.rglob('*.class'):packed.write(f,f.relative_to(dest))
        hand='CompactNativeHandInput.jar';shutil.copyfile(archive/'game/mods'/hand,game/'mods'/hand)
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.handinput.enable=true','-Dspire.rewardbelt.mode='+mode,
                   '-Dspire.rewardbelt.r0='+str(rng[0]),'-Dspire.rewardbelt.r1='+str(rng[1]),'-Dspire.rewardbelt.n='+str(rng[2]),'-Dspire.rewardbelt.file='+str(root/'rnglog')]
        args+=['mods/R7RewardBelt.jar','mods/'+hand]
        for path,meta in json.loads((archive/'target.json').read_text())['initial_preferences'].items():
            if digest(game/path)!=meta['initial_sha256']:
                assert digest(Path(meta['source']))==meta['initial_sha256'];shutil.copyfile(meta['source'],game/path)
        jobs=[dict(before=compact(r['before']['raw']),aid=r['aid'],command=r['command']) for r in history]
        (root/'jobs.json').write_text(json.dumps(dict(jobs=jobs,mode=mode)))
        shutil.copyfile(context.HERE/'native_peer.py',root/'peer.py');shutil.copyfile(context.HERE.parent/'snecko/native_peer.py',root/'shared.py')
        with (root/'log').open('w') as log:
            proc=subprocess.Popen(['/usr/bin/nice','-n','10',*args],cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                    env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            started=time.monotonic();result={}
            try:
                while proc.poll() is None and time.monotonic()-started<180:
                    if (root/'state.json').exists():
                        result=json.loads((root/'state.json').read_text())
                        if result['status']!='running':break
                    if (game/'communication_mod_errors.log').exists():
                        err=(game/'communication_mod_errors.log').read_text(errors='replace')
                        if 'Traceback' in err:raise RuntimeError(err[-1500:])
                    time.sleep(.5)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if result.get('status')!='settled':
            (Path('/private/tmp')/('r7-reward-belt-'+mode+'-diag.json')).write_text(json.dumps(result))
            raise RuntimeError((result.get('status'),result.get('index'),(root/'log').read_text(errors='replace')[-600:]))
        result.update(development=True,seed=15,condition_seed=target,fixture='replace belt at floor 1 and set potion RNG to recorded target',mode=mode,
                      fixture_source=digest(context.HERE/'SeededReward.java'),jar=digest(archive/'game/desktop-1.0.jar'),opening_journal=digest(journal),initial_rng=rng,
                      captured_rng=(root/'rnglog').read_text().splitlines(),game_log_sha256=digest(root/'log'))
        context.campaign.write(context.HERE/('ORIGINAL_'+mode+'.json'),result)
        print(mode,[r['belt'] for r in result['witnesses']],result['captured_rng'][-1],flush=True)
if __name__=='__main__':
    import sys
    for case in sys.argv[1:]:run(case)
