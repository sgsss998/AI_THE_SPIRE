"""Reach The Cleric from an ordinary Neow start with the known development seed and original inputs."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

from ...background_native.collect_fresh import initial_profile
from ...background_native.menu_probe import stage
from ...background_native.offscreen_probe import compile_sources, digest, ROOT, R6
from ...deep_events.distilled import sample
from . import survey


def run():
    seed=2000020
    row=next(r for r in survey.campaign.read(survey.HERE/'ROUTES.json') if r['seed']==seed)
    e,s,f=survey.session(row['process'],seed);jobs=[]
    for a in row['actions']:
        jobs.append(dict(prior=sample.compact(e,f),aid=a))
        f=survey.step(s,f,a)
    assert f.page=='REMOVE_GRID' and len(jobs)==21
    with tempfile.TemporaryDirectory(prefix='r7-cleric-',dir='/private/tmp') as directory:
        temp=Path(directory);game,command=stage(temp);initial_profile(game)
        java,props,cp=compile_sources(temp,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        n,display,back=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],capture_output=True,text=True,check=True).stdout.strip().split('=')
        assert n==back==str(seed)
        (temp/'plan.json').write_text(json.dumps(dict(display=display,jobs=jobs)))
        shutil.copyfile(survey.HERE/'cleric_peer.py',temp/'peer.py')
        shutil.copyfile(sample.HERE/'peer.py',temp/'shared.py')
        command[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.settledstate.enable=true']
        with (temp/'log').open('w') as log:
            proc=subprocess.Popen(['/usr/bin/nice','-n','10',*command],cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                                  start_new_session=True,env=dict(os.environ,HOME=str(temp/'home'),
                                      JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(temp/'home')))
            result={};begin=time.monotonic()
            try:
                while proc.poll() is None and time.monotonic()-begin<230:
                    if (temp/'state.json').exists():
                        result=json.loads((temp/'state.json').read_text())
                        if result['status']!='running':break
                    if (game/'communication_mod_errors.log').exists():
                        msg=(game/'communication_mod_errors.log').read_text(errors='replace')
                        if 'Traceback' in msg:raise RuntimeError(msg[-1600:])
                    time.sleep(.4)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(4)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if result.get('status')!='settled':
            Path('/private/tmp/r7_cleric_diag.json').write_text(json.dumps(result))
            raise RuntimeError((result.get('status'),result.get('index'),result.get('phase'),(temp/'log').read_text(errors='replace')[-380:]))
        grids=result['grids']
        last_choice=next(r for r in reversed(grids) if r.get('sent','').startswith('choose ') and r['screen']=='GRID')
        selected=last_choice['shown'][int(last_choice['sent'].split()[1])]
        assert grids[-1]['deck']==[c for c in grids[0]['deck'] if c[0]!=selected[0]] and grids[-1]['gold']==137
        result.update(seed=seed,display=display,original=digest(R6/'game/desktop-1.0.jar'),fixture=False,
                      source='known development seed from Neow, genuine offscreen original',selected=selected,
                      journal=survey.campaign.sha(survey.HERE/'cleric_peer.py'))
        survey.campaign.write(survey.HERE/'CLERIC_ORIGINAL.json',result)
        print(seed,[r.get('sent') for r in grids],selected[1],flush=True)


if __name__=='__main__':
    run()
