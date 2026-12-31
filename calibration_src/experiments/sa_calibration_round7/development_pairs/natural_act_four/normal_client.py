"""Use a private retail process with the ordinary saved preferences, no fixture mod, and no desktop inputs."""
import json,os,shutil,signal,subprocess,tempfile,time
from pathlib import Path
from ...background_native.menu_probe import stage
from ...background_native.collect_fresh import initial_profile
from ...background_native.offscreen_probe import compile_sources,ROOT,R6,digest

def run(seed,label,sources,peer,prepare):
    if sources:raise ValueError('The natural replay accepts the base retail client only')
    with tempfile.TemporaryDirectory(prefix='r7-act4-original-',dir='/private/tmp') as tmp:
        root=Path(tmp);game,args=stage(root);initial_profile(game)
        java,props,cp=compile_sources(root,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        a,display,b=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],check=True,capture_output=True,text=True).stdout.strip().split('=')
        assert a==b==str(seed)
        assert prepare(root,display)==[]
        shutil.copyfile(peer,root/'peer.py')
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60']
        with (root/'game.log').open('w') as log:
            proc=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            try:
                # A deep Silent run may need over an hour of original animations.
                # The peer separately stops after one minute at an unchanged decision.
                deadline=time.monotonic()+4*3600
                while proc.poll() is None and time.monotonic()<deadline:
                    if (root/'result').exists():break
                    time.sleep(1)
            finally:
                if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(4)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if not (root/'result').exists():raise RuntimeError('Original game exited before the next recorded decision: '+(root/'game.log').read_text(errors='replace')[-900:])
        out=json.loads((root/'result').read_bytes());out.update(seed=seed,source=digest(R6/'game/desktop-1.0.jar'),peer_sha256=digest(peer))
        return out
