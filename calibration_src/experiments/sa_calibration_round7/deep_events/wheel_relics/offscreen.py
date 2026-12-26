import json,os,shutil,signal,subprocess,tempfile,time,zipfile
from pathlib import Path
from ...background_native.menu_probe import stage
from ...background_native.collect_fresh import initial_profile
from ...background_native.offscreen_probe import compile_sources,digest,ROOT,R6
from .sample import HERE,write,read,SEED
from experiments.common_relic193.pools import core_pools

def run(branch):
    seed=SEED;row=read(HERE/'NATURAL.json')[0]; mapping,_=core_pools(); claim=branch!='skip'
    if branch=='kunai':row['pools']['uncommon'][:2]=reversed(row['pools']['uncommon'][:2])
    with tempfile.TemporaryDirectory(prefix='r7-private-wheel-',dir='/private/tmp') as tmp:
        t=Path(tmp);game,args=stage(t);initial_profile(game)
        java,props,cp=compile_sources(t,HERE/'FixtureWheel.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        a,display,b=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],check=True,text=True,capture_output=True).stdout.strip().split('=');assert a==b==str(seed)
        meta=dict(modid='r7wheel',name='Original Wheel controlled case',version='1.0.0',author_list=['R7'],description='Place a saved development deck and per-floor RNG in the original event.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])
        with zipfile.ZipFile(game/'mods/Wheel.jar','w') as z:
            z.writestr('ModTheSpire.json',json.dumps(meta));cls=t/'r7/wheel/FixtureWheel.class';z.write(cls,cls.relative_to(t))
        (t/'deck').write_text('\n'.join([','.join(map(str,[seed,row['floor'],*map(int,row['room'][:3])])),*['~'.join(row['pools'][k]) for k in ('common','uncommon','rare')],*[','.join(map(str,row[k])) for k in ('misc','relic')],
            '~'.join(c[0]+':'+str(c[2]) for c in row['deck']),'~'.join(mapping[k]+':'+str(c-1) for k,c in row['held'])]))
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.r7.wheel='+str(t/'deck')];args.append('mods/Wheel.jar')
        shutil.copyfile(HERE/'peer.py',t/'peer.py')
        (t/'inputs').write_text(json.dumps(dict(display=display,claim=claim)))
        result={};start=time.monotonic()
        with (t/'log').open('w') as log:
            proc=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,HOME=str(t/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(t/'home')))
            try:
                while proc.poll() is None and time.monotonic()-start<135:
                    if (t/'out').exists():
                        result=json.loads((t/'out').read_text())
                        if result['status']!='running':break
                    time.sleep(.4)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(4)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        errors=(game/'communication_mod_errors.log'); result.update(kind='directed actual original UI; from-seed path to actual floor is simulated',seed=seed,source=digest(R6/'game/desktop-1.0.jar'),fixture_sha256=digest(HERE/'FixtureWheel.java'),controlled=['master deck','held relics','player resources','floor','act','event','misc and relic RNG','ordered relic pools'],branch=branch,installed=(t/'installed').exists())
        if result.get('status')!='settled':
            (Path('/private/tmp')/f'r7-wheel-{branch}-diagnostic').write_text(json.dumps(result)+'\n'+(errors.read_text(errors='replace')[-3000:] if errors.exists() else '')+'\n'+(t/'log').read_text(errors='replace')[-8000:]);raise RuntimeError((seed,result.get('index'),result.get('status')))
        actual=result['rows'];old=actual[0];final=actual[-1];prize='Kunai' if branch=='kunai' else 'Toxic Egg 2'
        assert all(d['deck']==old['deck'] and (d['hp'],d['max_hp'],d['gold'])==(old['hp'],old['max_hp'],old['gold']) for d in actual)
        assert final['held']==old['held']+([[prize,-1]] if claim else [])
        assert actual[3]['rewards'][0]['relic']['id']==prize
        write(HERE/f'NATIVE_{branch}.json',result)
if __name__=='__main__':
    import sys
    run(sys.argv[1])
