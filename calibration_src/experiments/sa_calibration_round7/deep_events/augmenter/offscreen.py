import json,os,shutil,signal,subprocess,tempfile,time,zipfile
from pathlib import Path
from ...background_native.menu_probe import stage
from ...background_native.collect_fresh import initial_profile
from ...background_native.offscreen_probe import compile_sources,digest,ROOT,R6
from .sample import HERE,write,read

def run(seed):
    row=next(r for r in read(HERE/'INPUTS.json') if r['seed']==seed);pair=next(r for r in read(HERE/'RESULTS.json') if r['seed']==seed)
    with tempfile.TemporaryDirectory(prefix='r7-private-augment-',dir='/private/tmp') as tmp:
        t=Path(tmp);game,args=stage(t);initial_profile(game)
        java,props,cp=compile_sources(t,HERE/'FixtureAugment.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        a,display,b=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],check=True,text=True,capture_output=True).stdout.strip().split('=');assert a==b==str(seed)
        meta=dict(modid='r7augmenter',name='Original Augmenter controlled case',version='1.0.0',author_list=['R7'],description='Place a saved development deck and per-floor RNG in the original event.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])
        with zipfile.ZipFile(game/'mods/Augmenter.jar','w') as z:
            z.writestr('ModTheSpire.json',json.dumps(meta));cls=t/'r7/augment/FixtureAugment.class';z.write(cls,cls.relative_to(t))
        (t/'deck').write_text(','.join(map(str,[seed,row['floor'],*row['rng']]))+'\n'+'\n'.join(c[0]+'~'+str(c[2]) for c in row['deck']))
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.r7.augmenter='+str(t/'deck')];args.append('mods/Augmenter.jar')
        shutil.copyfile(HERE/'peer.py',t/'peer.py')
        i,j=pair['first_two'];(t/'inputs').write_text(json.dumps(dict(display=display,first=i,second=j)))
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
        errors=(game/'communication_mod_errors.log'); result.update(kind='directed actual original UI; from-seed path to actual floor is simulated',seed=seed,source=digest(R6/'game/desktop-1.0.jar'),fixture_sha256=digest(HERE/'FixtureAugment.java'),controlled=['master deck','floor','event','misc RNG'],installed=(t/'installed').exists())
        if result.get('status')!='settled':
            (Path('/private/tmp')/f'r7-augmenter-{seed}-diagnostic').write_text(json.dumps(result)+'\n'+(errors.read_text(errors='replace')[-3000:] if errors.exists() else '')+'\n'+(t/'log').read_text(errors='replace')[-8000:]);raise RuntimeError((seed,result.get('index'),result.get('status')))
        actual=result['rows'];old=actual[0]['deck'];positions=[k for k,c in enumerate(old) if c[1] not in ('AscendersBane','Necronomicurse','CurseOfTheBell')]
        assert [c[1:] for c in old]==[[c[0],c[2]] for c in row['deck']] and all(data['shown']==[old[k] for k in positions] and not data['confirm'] and data['num']==2 for data in actual[1:-1])
        assert actual[-1]['deck'][:-2]==[c for k,c in enumerate(old) if k not in (i,j)] and [c[1] for c in actual[-1]['deck'][-2:]]==pair['faces']
        write(HERE/f'NATIVE_{seed}.json',result)
if __name__=='__main__':
    import sys
    run(int(sys.argv[1]))
