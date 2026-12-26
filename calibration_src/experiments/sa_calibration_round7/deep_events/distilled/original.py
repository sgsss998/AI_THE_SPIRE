import gzip,json,os,shutil,signal,subprocess,tempfile,time,zipfile
from pathlib import Path
from ...background_native.menu_probe import stage
from ...background_native.collect_fresh import initial_profile
from ...background_native.offscreen_probe import compile_sources,digest,ROOT,R6
from .sample import HERE,SEED,read,write

def run(branch):
    louse=branch.startswith('louse'); full=branch.startswith('full'); number=branch.removeprefix('louse').removeprefix('full')
    seed=1479678377610447606 if louse else SEED
    origin=read(HERE/('LOUSE_INPUTS.json' if louse else 'ORIGIN.json')) if not full else read(HERE/f'PLAN_{number}.json')
    with tempfile.TemporaryDirectory(prefix='r7-private-discovery-',dir='/private/tmp') as tmp:
        t=Path(tmp);game,args=stage(t);initial_profile(game)
        java,props,cp=compile_sources(t,HERE/'ObserveChaos.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        a,display,b=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],check=True,text=True,capture_output=True).stdout.strip().split('=');assert a==b==str(seed)
        meta=dict(modid='r7chaosread',name='Read original Discovery chronology',version='1.0.0',author_list=['R7'],description='Read queued actions, real piles and RNG.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])
        with zipfile.ZipFile(game/'mods/ChaosRead.jar','w') as z:
            z.writestr('ModTheSpire.json',json.dumps(meta));cls=t/'r7/chaos/ObserveChaos.class';z.write(cls,cls.relative_to(t))
        jar='CompactNativeHandInput.jar';shutil.copyfile(ROOT/'native_runtime/compact_fixture_hand_potion193_seed15/game/mods'/jar,game/'mods'/jar)
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.r7.chaoslog='+str(t/'chaos.tsv'),'-Dspire.settledstate.enable=true','-Dspire.handinput.enable=true'];args.extend(['mods/'+jar,'mods/ChaosRead.jar'])
        shutil.copyfile(HERE/'peer.py',t/'peer.py')
        (t/'inputs').write_text(json.dumps(dict(display=display,branch=number,full=full,jobs=origin['inputs'] if full else origin['prior'],endpoint=origin.get('endpoint'),offers=['Wraith Form v2','Well Laid Plans','Infinite Blades'] if louse else ['Crippling Poison','Flying Knee','Riddle With Holes'])))
        result={};start=time.monotonic()
        with (t/'log').open('w') as log:
            proc=subprocess.Popen(['/usr/bin/nice','-n','10',*args],cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,HOME=str(t/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(t/'home')))
            try:
                while proc.poll() is None and time.monotonic()-start<(650 if full or louse else 225):
                    if (t/'current').exists():
                        result=json.loads((t/'current').read_text())
                        if result['status']!='running':break
                    time.sleep(.45)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(4)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        result.update(seed=seed,display=display,source=digest(R6/'game/desktop-1.0.jar'),observer=digest(HERE/'ObserveChaos.java'),receiver=digest(game/'mods'/jar),branch=branch,fixture=False,source_game='Original full game from named development seed, physical private action commands')
        if result.get('status') not in ('settled','skip_unavailable','natural_terminal'):
            (Path('/private/tmp')/f'r7-distilled-{branch}-diag.json').write_text(json.dumps(result));error=game/'communication_mod_errors.log'
            if error.exists():print(error.read_text(errors='replace')[-1200:])
            print((t/'log').read_text(errors='replace')[-500:]);raise RuntimeError((branch,result.get('index'),result.get('status')))
        write(HERE/f'NATIVE_{branch}.json',result)
        if (t/'chaos.tsv').exists():
            with gzip.open(HERE/f'QUEUE_{branch}.tsv.gz','wb') as out:out.write((t/'chaos.tsv').read_bytes())
if __name__=='__main__':
    import sys
    run(sys.argv[1])
