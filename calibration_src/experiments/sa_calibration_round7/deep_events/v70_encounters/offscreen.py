from pathlib import Path
import fcntl,json,os,signal,subprocess,shutil,tempfile,time,zipfile
from . import sample
from ...background_native.menu_probe import stage
from ...background_native.collect_fresh import initial_profile
from ...background_native.offscreen_probe import compile_sources,digest,ROOT,R6
def run(seed):
    row=next(r for r in sample.read(sample.HERE/'INPUTS.json') if r['seed']==seed);augment=seed==sample.AUGMENT;match=seed==sample.MATCH
    with tempfile.TemporaryDirectory(prefix='r7-encounter-',dir='/private/tmp') as tmp:
        tmp=Path(tmp);game,args=stage(tmp);initial_profile(game)
        java,props,cp=compile_sources(tmp,sample.HERE/'FixtureEncounter.java',sample.HERE/'MatchObserver.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        a,display,b=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],check=True,text=True,capture_output=True).stdout.strip().split('=');assert a==b==str(seed)
        meta=dict(modid='r7oldencounter',name='Original encounter calibration',version='1.0.0',author_list=['R7'],description='Place a development position in the vanilla event.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])
        with zipfile.ZipFile(game/'mods/Encounter.jar','w') as z:
            z.writestr('ModTheSpire.json',json.dumps(meta));cl=tmp/'r7/v70/FixtureEncounter.class';z.write(cl,cl.relative_to(tmp));cl=tmp/'r7/v70/MatchObserver.class';z.write(cl,cl.relative_to(tmp))
        kind='augmenter' if augment else 'match' if match else 'goop';hp,mx,gold,floor,*_=row['resource'];rng=row['rng']
        if match:
            init=sample.read(sample.HERE/'MATCH_START.json');rng=init['card_rng'];floor=init['floor']
        state=[seed,int(floor),int(hp),int(mx),int(gold),*rng,kind]
        (tmp/'config').write_text(','.join(map(str,state))+'\n'+'\n'.join(c[0]+'~'+str(c[2]) for c in row['deck']))
        (tmp/'inputs').write_text(json.dumps(dict(display=display,kind=kind,slot=int(augment),event_id='Drug Dealer' if augment else 'World of Goop',count=3 if augment else 2,first=13,second=1)))
        shutil.copyfile(sample.HERE/('match_peer.py' if match else 'peer.py'),tmp/'peer.py')
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.r7.encounter='+str(tmp/'config')];args.append('mods/Encounter.jar')
        result={};start=time.monotonic()
        with (tmp/'log').open('w') as log:
            p=subprocess.Popen(['/usr/bin/nice','-n','10',*args],cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,HOME=str(tmp/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(tmp/'home')))
            try:
                while p.poll() is None and time.monotonic()-start<150:
                    if (tmp/'state').exists():
                        result=json.loads((tmp/'state').read_text())
                        if result.get('status')!='running':break
                    time.sleep(.4)
            finally:
                if p.poll() is None:
                    os.killpg(p.pid,signal.SIGTERM)
                    try:p.wait(4)
                    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
        if result.get('status')!='settled':
            Path('/private/tmp/r7-encounter-'+kind+'-diag').write_text(json.dumps(result)+'\n'+(tmp/'log').read_text(errors='replace')[-1200:]);raise RuntimeError((kind,result.get('status'),result.get('index')))
        sample.write(sample.HERE/f'NATIVE_{seed}.json',dict(seed=seed,source=digest(R6/'game/desktop-1.0.jar'),scope='directed retail event, actual game controls, development seed from simulator',controlled=['event room','permanent deck','relics','potion','floor','HP','gold','misc RNG'],**result))
if __name__=='__main__':
    # This tool always owns only one offscreen retail process, including concurrent local invocations.
    with open('/private/tmp/r7-encounter-original.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        import sys
        seeds=list(map(int,sys.argv[1:])) or [sample.AUGMENT,sample.GOOP,sample.MATCH]
        for seed in seeds:run(seed)
