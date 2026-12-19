"""Replay development seed 4000025 from Neow through the natural purchase and gift decisions."""
import json, os, shutil, signal, subprocess, tempfile,time
from pathlib import Path
from ...background_native.collect_fresh import initial_profile
from ...background_native.menu_probe import stage
from ...background_native.offscreen_probe import compile_sources,digest,ROOT,R6
from ...deep_events.distilled import sample
from . import context as c


def run():
    seed=4000025;route=next(r for r in c.routes() if r['seed']==seed);engine,own,frame=c.at(route,index=0);jobs=[]
    for a in route['actions']:
        jobs.append(dict(prior=sample.compact(engine,frame),aid=a));frame=c.step(own,frame,a)
    with tempfile.TemporaryDirectory(prefix='r7-belt-cauldron-',dir='/private/tmp') as tmp:
        root=Path(tmp);game,args=stage(root);initial_profile(game)
        java,props,cp=compile_sources(root,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        n,display,back=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],capture_output=True,text=True,check=True).stdout.strip().split('=')
        assert n==back==str(seed)
        (root/'plan.json').write_text(json.dumps(dict(display=display,jobs=jobs)))
        shutil.copyfile(c.HERE/'shop_peer.py',root/'peer.py');shutil.copyfile(sample.HERE/'peer.py',root/'shared.py')
        hand='CompactNativeHandInput.jar';archive=ROOT/'native_runtime/compact_fixture_hand_potion193_seed15'
        shutil.copyfile(archive/'game/mods'/hand,game/'mods'/hand)
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.handinput.enable=true'];args+=['mods/'+hand]
        with (root/'log').open('w') as logs:
            proc=subprocess.Popen(['/usr/bin/nice','-n','10',*args],cwd=game,stdin=subprocess.DEVNULL,stdout=logs,stderr=subprocess.STDOUT,start_new_session=True,
                        env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            result={};start=time.monotonic()
            try:
                while proc.poll() is None and time.monotonic()-start<200:
                    if (root/'state.json').exists():
                        result=json.loads((root/'state.json').read_text())
                        if result['status']!='running':break
                    if (game/'communication_mod_errors.log').exists():
                        msg=(game/'communication_mod_errors.log').read_text(errors='replace')
                        if 'Traceback' in msg:raise RuntimeError(msg[-1400:])
                    time.sleep(.4)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if result.get('status')!='settled':
            Path('/private/tmp/r7-reward-shop-diagnostic.json').write_text(json.dumps(result))
            raise RuntimeError((result.get('status'),result.get('index'),(root/'log').read_text(errors='replace')[-280:]))
        result.update(seed=seed,fixture=False,display=display,source='known development seed from Neow',jar=digest(R6/'game/desktop-1.0.jar'))
        c.campaign.write(c.HERE/'CAULDRON_ORIGINAL.json',result)
        print(result['status'],result['index'],[r['screen'] for r in result['receipts']])
if __name__=='__main__':run()
