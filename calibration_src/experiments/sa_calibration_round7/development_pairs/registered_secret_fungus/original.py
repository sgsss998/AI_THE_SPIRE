"""Play Secret Technique from a recorded position in the installed, unmodified desktop game."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import gzip
import json
import os
import shutil
import signal
import subprocess
import sys
import time

from silent_env.observation import schema
from ...background_native.offscreen_probe import compile_sources, digest, R6, RETAIL, ROOT
from ..registered_ordinary_lethal import original as stand
from ..registered_death_lifecycle import original as death
from .source import HERE

def plan(case, slot, healthy):
    b=case['before']
    enums={v+1:k for k,v in schema()['enums']['Intent'].items()}
    actors=[dict(a, move=h['move_name'], move_field=stand.MOVES[h['move_name']], misc=h['misc'],
                 intent=enums[raw[7]],displayed_damage=int(raw[8]),hits=int(raw[9]))
            for a,h,raw in zip(b['rows']['rows'],b['hidden']['rows'],b['raw_rows'],strict=True)]
    if healthy:
        actors[0]['hp']+=4
    pile=lambda cards:[[b['names'][row[0]-1],*row[1:]] for row in cards]
    names={name:code for code,name in death.cards.REL.items()}
    return dict(index=9111,seed=case['job']['seed'],floor=5,act=1,turn=1,actors=actors,stats=b['cash_hp'],
        powers={k[7:].upper():int(n) for k,n in b['player'].items() if k.startswith('status_')},
        block=int(b['player']['block']),energy=int(b['player'].get('energy',0)),held=[[death.cards.paired.native_relic(names[k]),int(v)-1] for k,v in b['relics']],
        belt=[None,None],piles=[pile(cs) for cs in b['piles'][:3]],exhaust=pile(b['exhaust']),
        commands=['play 1',f'choose {slot}','stop'],screens=['NONE','GRID','NONE'],
        **{k:b['hidden'][k] for k in ('ai','card','shuffle')})

def run(slot, healthy=False, follow=False):
    case=stand.survey.d.read(HERE/'CASE_9111.json');cfg=plan(case,slot,healthy)
    if follow:
        cfg['commands'].insert(-1,'end');cfg['screens'].insert(-1,'NONE')
    app=R6/'game';assert digest(app/'desktop-1.0.jar')==RETAIL
    with TemporaryDirectory(prefix='r7-secret-fungus-',dir='/private/tmp') as td:
        root=Path(td);game=root/'game';game.mkdir()
        for key in ('desktop-1.0.jar','ModTheSpire.jar','jre'):
            (game/key).symlink_to(app/key)
        for key in ('preferences','betaPreferences'):
            shutil.copytree(app/key,game/key)
        for key in ('saves','runs','sendToDevs','mods'):
            (game/key).mkdir()
        for key in ('build.properties','info.displayconfig','twitchconfig.txt'):
            shutil.copyfile(app/key,game/key)
        mods=['BaseMod','CommunicationMod','NativeGameOracle','SettledStateExtension']
        for k in mods:
            (game/'mods'/f'{k}.jar').symlink_to(app/'mods'/f'{k}.jar')
        room=root/'CurlRoom.java';room.write_text(stand.room())
        hand=root/'FixtureHand.java';hand.write_text(death.previous.witness())
        src=[room,hand,death.previous.previous.exits.source.HERE/'PriorCasualty.java',death.HERE/'Moves.java',
             stand.survey.HERE/'Barrier.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java']
        java,props,cp=compile_sources(root,*src)
        seed=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',str(cfg['seed'])],text=True).strip().split('=')
        assert seed[0]==seed[2]==str(cfg['seed'])
        (root/'plan').write_text(json.dumps(dict(cfg,display=seed[1])))
        with ZipFile(game/'mods/R7Trial.jar','w') as jar:
            jar.writestr('ModTheSpire.json',json.dumps(dict(modid='r7trial',name='R7 controlled position',version='1.0.0',author_list=['R7'],
                         description='Reproduce an observed combat state',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])))
            for cl in (root/'r7').rglob('*.class'):
                jar.write(cl,cl.relative_to(root))
        peer=root/'peer.py';shutil.copyfile(death.previous.source.HERE/'causal_peer.py',peer)
        home=root/'home'; comm=home/'Library/Preferences/ModTheSpire/CommunicationMod';comm.mkdir(parents=True)
        (comm/'config.properties').write_text(f'runAtGameStart=true\nverbose=false\ncommand=/usr/bin/python3 {peer} {root}\n')
        tmp=root/'tmp';tmp.mkdir()
        args=[java,'-Xmx1200m','-Dspire.settledstate.enable=true',f'-Duser.home={home}',f'-Djava.io.tmpdir={tmp}',f'-Dr7.curl={root}',
              '-jar','ModTheSpire.jar','--skip-launcher','--mods','basemod,CommunicationMod,nativegameoracle,settledstateextension,r7trial']
        with (root/'log').open('w') as log:
            proc=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                                  env=dict(os.environ,HOME=str(home)))
            end=time.monotonic()+150
            try:
                while time.monotonic()<end and proc.poll() is None:
                    if (root/'result').is_file() and json.loads((root/'result').read_bytes()).get('status')!='running':break
                    time.sleep(.3)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        doc=json.loads((root/'result').read_bytes()) if (root/'result').is_file() else {}
        if doc.get('status')!='settled':
            print('diagnostic',doc.get('status'),str(doc.get('last'))[:240],(root/'log').read_text()[-2200:],flush=True)
            raise RuntimeError('Installed desktop game did not finish the requested inputs')
        doc.pop('last');doc.update(source=RETAIL,position=stand.survey.d.sha(HERE/'CASE_9111.json'),cfg=cfg,
           peer=digest(peer),fixture_sources={f.name:digest(f) for f in src},damage=[json.loads(line) for line in (root/'barrier').read_text().splitlines()] if (root/'barrier').exists() else [])
        name=f'ORIGINAL_{slot}'+('_nonlethal' if healthy else '')+('_end' if follow else '')+'.json.gz'
        (HERE/name).write_bytes(gzip.compress(json.dumps(doc,separators=(',',':')).encode(),mtime=0))
        print(name,[(x['command'],[m['current_hp'] for m in x['actors']]) for x in doc['rows']],flush=True)
if __name__=='__main__':run(int(sys.argv[1]),'--nonlethal' in sys.argv[2:],'--end' in sys.argv[2:])
