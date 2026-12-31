"""Click the three reward choices on the installed desktop game with a separate profile."""
import json,os,shutil,signal,subprocess,sys,time,zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round7.background_native.offscreen_probe import R6,ROOT,RETAIL,compile_sources,digest
from experiments.sa_calibration_round7.development_pairs.elite_modifiers.original import HERE as FIXTURE
HERE=Path(__file__).resolve().parent

def run(branch):
    target=HERE/f'ORIGINAL_{branch}.json'
    if target.exists():raise ValueError('Capture already exists')
    plan=json.loads((HERE/'INPUTS.json').read_text())['request'];assets=R6/'game'
    assert digest(assets/'desktop-1.0.jar')==RETAIL
    with TemporaryDirectory(prefix='r7-owned-322-') as td:
        root=Path(td);game=root/'profile';game.mkdir()
        for name in ('desktop-1.0.jar','ModTheSpire.jar','jre','build.properties','twitchconfig.txt'):
            (game/name).symlink_to(assets/name)
        for name in ('runs','saves','mods','sendToDevs'):(game/name).mkdir()
        for name in ('preferences','betaPreferences'):
            shutil.copytree(assets/name,game/name)
        shutil.copyfile(assets/'info.displayconfig',game/'info.displayconfig')
        home=root/'home';pref=home/'Library/Preferences/ModTheSpire/CommunicationMod'
        pref.mkdir(parents=True);tmp=root/'tmp';tmp.mkdir()
        for name in ('BaseMod.jar','CommunicationMod.jar'):
            (game/'mods'/name).symlink_to(assets/'mods'/name)
        java,props,cp=compile_sources(root,FIXTURE/'FixtureInventory.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        text=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',plan['seed']],text=True)
        a,display,b=text.strip().split('=');assert a==b==plan['seed']
        peer=FIXTURE/'peer.py'
        if branch=='skip':
            marker="            if label.startswith('@') and last['screen']=='CARD_REWARD':"
            text=peer.read_text()
            assert text.count(marker)==1
            skip="""            if label=='@skip' and last['screen']=='CARD_REWARD' and 'skip' in cmds:
                rows.append(dict(**last,sent='skip',selected='skip'))
                save('running');print('skip',flush=True);deadline=time.monotonic()+26
                continue
"""
            peer=root/'skip_peer.py';peer.write_text(text.replace(marker,skip+marker))
        (root/'peer.py').symlink_to(peer)
        (pref/'config.properties').write_text('runAtGameStart=true\nverbose=false\ncommand=/usr/bin/python3 '+str(root/'peer.py')+' '+str(root)+'\n')
        (root/'plan').write_text(json.dumps(dict(display=display,choices=['relic','card',{'bowl':'bowl','card':'@0','skip':'@skip'}[branch]],floor=13)))
        (root/'start').write_text(json.dumps(plan))
        with zipfile.ZipFile(game/'mods/R7Trial.jar','w') as jar:
            jar.writestr('ModTheSpire.json',json.dumps(dict(modid='r7trial',name='Registered reward trial',version='1.0.0',
                author_list=['R7'],description='Set the registered elite reward and record its choices',sts_version='12-18-2022',
                mts_version='3.30.3',dependencies=['basemod'])))
            for cl in (root/'r7').rglob('*.class'):jar.write(cl,cl.relative_to(root))
        command=[str(java),'-Xmx2G','-Duser.home='+str(home),'-Djava.io.tmpdir='+str(tmp),'-Dspire.r7.inventory='+str(root/'start'),
                 '-jar','ModTheSpire.jar','--skip-launcher','--mods','basemod,CommunicationMod,r7trial']
        log=root.parent/('r7-322-desktop-'+branch+'.log')
        with log.open('w') as out:
            proc=subprocess.Popen(command,cwd=game,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,
                                    start_new_session=True,env=dict(os.environ,HOME=str(home)))
            try:
                start=time.monotonic();result=root/'result';row={}
                while proc.poll() is None and time.monotonic()-start<170:
                    if result.is_file():
                        row=json.loads(result.read_bytes())
                        if row['status']!='running':break
                    time.sleep(.25)
                if not result.is_file() or row['status']!='settled':
                    raise RuntimeError('Original reward did not reach the confirmation: '+str(log))
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        row.pop('last',None)
        row.update(seed=plan['seed'],game=RETAIL,fixture=digest(FIXTURE/'FixtureInventory.java'),peer=digest(peer),
                   origin='controlled original reward state',branch=branch)
        target.write_text(json.dumps(row,indent=2)+'\n')
        print([(x['screen'],x['options'],x['hp'],x['max_hp']) for x in row['rows']],flush=True)
if __name__=='__main__':run(sys.argv[1])
