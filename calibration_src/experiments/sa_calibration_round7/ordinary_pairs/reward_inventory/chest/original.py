"""Offscreen, same development seed, exact archived input prefix; no gameplay fixtures."""
import json,os,shutil,signal,subprocess,tempfile,time,zipfile
from pathlib import Path
from ....background_native.collect_fresh import initial_profile
from ....background_native.menu_probe import stage
from ....background_native.offscreen_probe import compile_sources,digest,ROOT,R6
from ...snecko.native_peer import compact
from . import sample as s


def run(before_mango,observe_rng=False):
    seed=s.campaign.read(s.SOURCE)['seed']
    archive=[json.loads(l) for l in s.JOURNAL.read_text().splitlines()]
    n=102 if before_mango else 103
    jobs=[dict(before=compact(r['before']['raw']),command=r['command']) for r in archive[:n]]
    with tempfile.TemporaryDirectory(prefix='r7-random5-brew-',dir='/private/tmp') as tmp:
        root=Path(tmp);game,args=stage(root);initial_profile(game)
        java,props,cp=compile_sources(root,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        a,display,b=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],capture_output=True,text=True,check=True).stdout.strip().split('=')
        assert a==b==str(seed)
        (root/'plan.json').write_text(json.dumps(dict(display=display,jobs=jobs,before_mango=before_mango)))
        shutil.copyfile(s.HERE/'original_peer.py',root/'peer.py');shutil.copyfile(s.HERE.parents[1]/'snecko/native_peer.py',root/'shared.py')
        name='CompactNativeHandInput.jar';source=ROOT/'native_runtime/compact_fixture_hand_potion193_seed15/game/mods'/name
        shutil.copyfile(source,game/'mods'/name)
        if observe_rng:
            classes=root/'observers';classes.mkdir();compile_sources(classes,s.HERE/'TreasureRng.java')
            with zipfile.ZipFile(game/'mods/R7TreasureRng.jar','w') as packed:
                packed.writestr('ModTheSpire.json',json.dumps(dict(modid='r7treasurerng',name='Original treasure RNG observer',version='1.0.0',author_list=['R7'],description='Read-only step evidence.',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])))
                for f in classes.rglob('*.class'):packed.write(f,f.relative_to(classes))
            args+=['mods/R7TreasureRng.jar'];args[1:1]=['-Dspire.readonly.treasure.rng='+str(root/'read_rng')]
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60','-Dspire.settledstate.enable=true','-Dspire.handinput.enable=true'];args+=['mods/'+name]
        with (root/'log').open('w') as log:
            proc=subprocess.Popen(['/usr/bin/nice','-n','10',*args],cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                                  env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            out={};start=time.monotonic()
            try:
                while proc.poll() is None and time.monotonic()-start<440:
                    if (root/'record.json').exists():
                        out=json.loads((root/'record.json').read_text())
                        if out['status']!='running':break
                    errors=game/'communication_mod_errors.log'
                    if errors.exists() and 'Traceback' in errors.read_text(errors='replace'):raise RuntimeError(errors.read_text()[-1400:])
                    time.sleep(.4)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if out.get('status')!='settled':
            j=min(n-1,out.get('index') or 0)
            Path('/private/tmp/r7-random5-brew-diag.json').write_text(json.dumps(dict(result=out,expected=jobs[j])))
            raise RuntimeError((out.get('status'),out.get('index')))
        out.update(seed=seed,display=display,prefix=n,journal_sha256=digest(s.JOURNAL),game_sha256=digest(R6/'game/desktop-1.0.jar'),fixture=False)
        if observe_rng:out.update(potion_rng=(root/'read_rng').read_text().splitlines(),rng_observer_source=digest(s.HERE/'TreasureRng.java'))
        name=('ORIGINAL_RNG_' if observe_rng else 'ORIGINAL_')+str(n+1)+'.json'
        s.campaign.write(s.HERE/name,out)
        print(n+1,[r['belt'] for r in out['receipts']],flush=True)
if __name__=='__main__':
    import sys
    for n in (x for x in sys.argv[1:] if x!='--rng'):
        if n not in ('103','104'):raise ValueError('Choose recorded input 103 or 104')
        run(n=='103','--rng' in sys.argv[1:])
