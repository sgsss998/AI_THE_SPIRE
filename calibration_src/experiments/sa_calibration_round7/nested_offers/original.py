from pathlib import Path
import json,os,shutil,signal,subprocess,tempfile,time,zipfile
from concurrent.futures import ProcessPoolExecutor
from ..background_native import menu_probe
from ..background_native.collect_fresh import initial_profile
from ..background_native.offscreen_probe import compile_sources,digest,ROOT,R6
from experiments.sa_calibration_round6.reference import write
from .peer import compact
HERE=Path(__file__).resolve().parent
RECORD=HERE.parent/'background_native/development/random04/recording'
def run(branch):
    lines=[json.loads(x) for x in (RECORD/'ACTIONS.jsonl').read_text().splitlines()];seed=lines[0]['before']['raw']['game_state']['seed']
    assert lines[137]['index']==138 and lines[137]['command']=='potion use 1' and lines[138]['command']=='choose 0'
    with tempfile.TemporaryDirectory(prefix='r7-original04-'+branch+'-',dir='/private/tmp') as tmp:
        root=Path(tmp);game,args=menu_probe.stage(root);initial_profile(game)
        java,props,cp=compile_sources(root,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java',HERE/'ObserveRandom.java')
        full=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],check=True,text=True,capture_output=True).stdout.strip()
        a,display,b=full.split('=');assert a==b==str(seed)
        metadata=dict(modid='r7readonlyoffer',name='R7 Read Only Offer Random',version='1.0.0',author_list=['R7'],description='Record existing card RNG state.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])
        with zipfile.ZipFile(game/'mods/R7ReadOnlyOffer.jar','w') as dest:
            dest.writestr('ModTheSpire.json',json.dumps(metadata));f=root/'r7/observer/ObserveRandom.class';dest.write(f,f.relative_to(root))
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.settledstate.enable=true','-Dspire.r7.offerLog='+str(root/'rng')]
        args.append('mods/R7ReadOnlyOffer.jar');shutil.copyfile(HERE/'peer.py',root/'peer.py')
        (root/'inputs').write_text(json.dumps(dict(branch=branch,display=display,jobs=[dict(command=x['command'],before=compact(x['before']['raw'])) for x in lines[:138]])))
        with (root/'log').open('w') as log:
            p=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            start=time.monotonic();o={}
            try:
                while p.poll() is None and time.monotonic()-start<560:
                    if (root/'progress').exists():
                        o=json.loads((root/'progress').read_text())
                        if o['status']!='running':break
                    if 'Traceback (most recent call last)' in ((game/'communication_mod_errors.log').read_text() if (game/'communication_mod_errors.log').exists() else ''):break
                    time.sleep(.4)
            finally:
                if p.poll() is None:
                    os.killpg(p.pid,signal.SIGTERM)
                    try:p.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
        o.update(seed=seed,display=display,branch=branch,original_hash=digest(R6/'game/desktop-1.0.jar'),source=digest(RECORD/'ACTIONS.jsonl'),observer=digest(HERE/'ObserveRandom.java'),
                 rng_history=(root/'rng').read_text().splitlines() if (root/'rng').exists() else [])
        if o.get('status')!='settled':
            o['log']=(root/'log').read_text()[-1500:];write(HERE/('DEBUG_'+branch+'.json'),o);raise RuntimeError((branch,o.get('index'),o.get('status')))
        write(HERE/('ORIGINAL_'+branch+'.json'),o)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as w:list(w.map(run,('drink','discard')))
