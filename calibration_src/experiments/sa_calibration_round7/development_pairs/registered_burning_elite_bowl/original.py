"""Drive a reward reconstructed from case 419 in the installed retail program."""
import gzip
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile
from experiments.sa_calibration_round7.background_native.offscreen_probe import compile_sources, digest, R6, RETAIL, ROOT

HERE=Path(__file__).resolve().parent
PLANS={
    'health':['key','gold','relic','card','bowl','potion','leave'],
    'first':['key','gold','relic','card','take0','leave'],
    'second':['key','gold','relic','potion','card','take1','leave'],
    'third':['key','gold','relic','card','back','card','take2','leave'],
    'skip':['key','gold','relic','leave'],
}

def run(label):
    case=json.loads((HERE/'CASE_419.json').read_bytes())
    position=case['states']['176']
    cfg=dict(position,seed=str(case['job']['seed']),choices=PLANS[label],gold_reward=position['rows'][0][1])
    app=R6/'game'
    assert digest(app/'desktop-1.0.jar')==RETAIL
    with TemporaryDirectory(prefix='r7-elite-bowl-',dir='/private/tmp') as temp:
        root=Path(temp); game=root/'game'; game.mkdir()
        for name in ('desktop-1.0.jar','ModTheSpire.jar','jre'):
            (game/name).symlink_to(app/name)
        for name in ('preferences','betaPreferences'):
            shutil.copytree(app/name,game/name)
        for name in ('saves','runs','sendToDevs','mods'):
            (game/name).mkdir()
        for name in ('build.properties','info.displayconfig','twitchconfig.txt'):
            shutil.copyfile(app/name,game/name)
        for name in ('BaseMod','CommunicationMod','NativeGameOracle','SettledStateExtension'):
            (game/'mods'/f'{name}.jar').symlink_to(app/'mods'/f'{name}.jar')
        java,props,cp=compile_sources(root,HERE/'Fixture.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        seed=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',cfg['seed']],text=True).strip().split('=')
        assert seed[0]==seed[2]==cfg['seed']
        (root/'start').write_text(json.dumps(dict(cfg,display=seed[1])))
        with ZipFile(game/'mods/R7Trial.jar','w') as trial:
            trial.writestr('ModTheSpire.json',json.dumps(dict(modid='r7trial',name='R7 controlled reward',version='1.0.0',author_list=['R7'],
                description='Restore a recorded elite reward',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])))
            for c in (root/'r7').rglob('*.class'):
                trial.write(c,c.relative_to(root))
        home=root/'home';comm=home/'Library/Preferences/ModTheSpire/CommunicationMod';comm.mkdir(parents=True)
        shutil.copyfile(HERE/'peer.py',root/'peer.py')
        (comm/'config.properties').write_text(f'runAtGameStart=true\nverbose=false\ncommand=/usr/bin/python3 {root}/peer.py {root}\n')
        tmp=root/'tmp';tmp.mkdir()
        args=[java,'-Xmx1000m','-Dspire.settledstate.enable=true',f'-Duser.home={home}',f'-Djava.io.tmpdir={tmp}',f'-Dr7.elite.bowl={root}',
              '-jar','ModTheSpire.jar','--skip-launcher','--mods','basemod,CommunicationMod,nativegameoracle,settledstateextension,r7trial']
        with (root/'log').open('w') as log:
            proc=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,HOME=str(home)))
            end=time.monotonic()+150
            try:
                while time.monotonic()<end and proc.poll() is None:
                    if (root/'result').exists() and json.loads((root/'result').read_bytes())['status']!='running':break
                    time.sleep(.4)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        result=json.loads((root/'result').read_bytes()) if (root/'result').exists() else {}
        if result.get('status')!='settled':
            diagnostic=Path('/private/tmp/r7-419-diagnostic-'+label)
            diagnostic.write_text(json.dumps(result)+'\n'+(root/'log').read_text()[-12000:])
            raise RuntimeError(diagnostic)
        result.pop('chest_trace',None)
        result.update(source=RETAIL,case=digest(HERE/'CASE_419.json'),plan=PLANS[label],fixture=digest(HERE/'Fixture.java'),peer=digest(HERE/'peer.py'))
        (HERE/f'ORIGINAL_{label}.json.gz').write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
        print(label,[(r['screen'],r['options']) for r in result['rows']],flush=True)
if __name__=='__main__':
    for label in sys.argv[1:] or PLANS:run(label)
