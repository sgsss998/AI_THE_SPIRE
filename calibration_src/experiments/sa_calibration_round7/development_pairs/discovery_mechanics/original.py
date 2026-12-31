"""Isolated original-game trial at the exact development reward position; controls run unmodified."""
import json,os,shutil,signal,subprocess,tempfile,time,zipfile
from pathlib import Path
from ...background_native.collect_fresh import initial_profile
from ...background_native.menu_probe import stage
from ...background_native.offscreen_probe import compile_sources,ROOT,R6,digest
from ...event_results.session import deck
from . import survey

def trial(labels, fname):
    baseline=survey.campaign.read(survey.HERE/'976.json')
    job=baseline['job']; rng=job['process_rng']
    e=survey.current.make_engine(process_words=rng['initial_words'],purchase_sound=rng['shop_pitch'])
    s=survey.current.make_session(e); f=s.reset(job['seed'])
    for a in baseline['actions']: f=survey.step(s,f,a)
    assert f.state.vector[:6]==(1,72,272,11,1,20)
    with tempfile.TemporaryDirectory(prefix='r7-bowl-',dir='/private/tmp') as temp:
        root=Path(temp); game,args=stage(root);initial_profile(game)
        java,props,cp=compile_sources(root,survey.HERE/'FixtureReward.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        enc=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(job['seed'])],capture_output=True,text=True,check=True)
        a,display,b=enc.stdout.strip().split('='); assert a==b==str(job['seed'])
        with zipfile.ZipFile(game/'mods/R7RewardBowl.jar','w') as jar:
            jar.writestr('ModTheSpire.json',json.dumps(dict(modid='r7rewardbowl',name='Reward trial',version='1.0.0',author_list=['R7'],description='Controlled reward encounter',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])))
            for c in (root/'r7').rglob('*.class'):jar.write(c,c.relative_to(root))
        (root/'deck').write_text('\n'.join(e._source._backend.CARD_IDS[i-1]+'~'+str(u) for i,u in deck(f.state.vector)))
        (root/'plan').write_text(json.dumps(dict(display=display,choices=labels)))
        shutil.copyfile(survey.HERE/'original_peer.py',root/'peer.py')
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.r7.bowl='+str(root/'deck')]
        args.append('mods/R7RewardBowl.jar')
        with (root/'log').open('w') as log:
            proc=subprocess.Popen(['/usr/bin/nice','-n','10',*args],cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            until=time.monotonic()+128;result={}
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
            p=Path('/private/tmp/r7-bowl-diag-'+fname);p.write_text(json.dumps(result,ensure_ascii=False)+'\n'+(root/'log').read_text(errors='replace')[-7000:]);raise RuntimeError(p)
        result.update(seed=job['seed'],source=digest(R6/'game/desktop-1.0.jar'),fixture='burning elite reward room, wallet, deck, resources, carried relics, three presented cards',fixture_source=digest(survey.HERE/'FixtureReward.java'))
        survey.campaign.write(survey.HERE/f'RETAIL_{fname}.json',result)
        print(fname,[(r['screen'],r['options'],r['hp'],r['max_hp']) for r in result['rows']],flush=True)
if __name__=='__main__':
    import sys
    cases={'health':['relic','card','bowl'],'card':['relic','card','skewer'],'key':['emerald_key','relic','card','bowl']}
    for name in sys.argv[1:] or ['health']:trial(cases[name],name)
