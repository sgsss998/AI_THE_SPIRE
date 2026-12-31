"""Run an isolated original retail process with a controlled starting room and retain subsequent real inputs."""
from pathlib import Path
import json,os,shutil,signal,subprocess,tempfile,time,zipfile
from ...background_native.collect_fresh import initial_profile
from ...background_native.menu_probe import stage
from ...background_native.offscreen_probe import compile_sources,ROOT,R6,digest

def run(seed,label,sources,peer,prepare):
    with tempfile.TemporaryDirectory(prefix='r7-reward-event-',dir='/private/tmp') as temp:
        root=Path(temp);game,args=stage(root);initial_profile(game)
        java,props,cp=compile_sources(root,*sources,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        text=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],capture_output=True,text=True,check=True).stdout.strip()
        a,display,b=text.split('=');assert a==b==str(seed)
        with zipfile.ZipFile(game/'mods/R7Trial.jar','w') as jar:
            jar.writestr('ModTheSpire.json',json.dumps(dict(modid='r7trial',name='R7 original trial',version='1.0.0',author_list=['R7'],description='Controlled starting position',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])))
            for cl in (root/'r7').rglob('*.class'):jar.write(cl,cl.relative_to(root))
        extras=prepare(root,display)
        shutil.copyfile(peer,root/'peer.py')
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60',*extras]
        args.append('mods/R7Trial.jar')
        with (root/'log').open('w') as log:
            proc=subprocess.Popen(['/usr/bin/nice','-n','10',*args],cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                    env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            until=time.monotonic()+600;result={}
            try:
                while proc.poll() is None and time.monotonic()<until:
                    if (root/'result').exists():
                        result=json.loads((root/'result').read_text())
                        if result['status']!='running':break
                    time.sleep(.4)
            finally:
                if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(5)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if result.get('status')!='settled':
            p=Path('/private/tmp/r7-reward-event-diag-'+label)
            p.write_text(json.dumps(result,ensure_ascii=False)+'\n'+(root/'log').read_text(errors='replace')[-9000:])
            raise RuntimeError(p)
        result.update(seed=seed,source=digest(R6/'game/desktop-1.0.jar'),
                      fixture_sources={f.name:digest(f) for f in sources})
        return result
