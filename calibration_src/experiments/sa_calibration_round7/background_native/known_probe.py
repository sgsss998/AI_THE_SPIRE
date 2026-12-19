from pathlib import Path
import hashlib,importlib.util,json,os,shutil,signal,subprocess,sys,tempfile,time
from . import menu_probe
from .offscreen_probe import HERE,ROOT,R6,compile_sources,digest
ARCHIVES={
 'r6':(6,6846117179527628677,'a4a99f5da2bbdd11e007d2018ff8ee2a608c69264daf6df3c8460a117cd988fc'),
 'r4':(4,-8683615973261774583,'a1d663d675d444dbe32d2e304430dbdfb71eb4d05d7261adbad6e2562c189b33'),
}

def instructions(root,archive):
    number,seed_num,pin=ARCHIVES[archive]
    journal=ROOT/f'experiments/sa_calibration_round{number}/fresh/ACTIONS.jsonl'
    if digest(journal)!=pin:raise ValueError('Historical input changed')
    if json.loads(journal.with_name('SEED.json').read_text())['signed']!=seed_num:raise ValueError('Historical seed changed')
    sys.path.insert(0,str(HERE))
    try:from .known_peer import project
    finally:sys.path.pop(0)
    rows=[json.loads(s) for s in journal.read_text().splitlines()]
    java,props,cp=compile_sources(root,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
    out=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip',str(seed_num)],check=True,text=True,capture_output=True).stdout.strip()
    unsigned,seed,signed=out.split('=');assert unsigned==signed==str(seed_num)
    from experiments.sa_calibration_round4.fresh import invocations
    calls=invocations.captures() if archive=='r4' else []
    def incidental(row):
        out=[]
        for seq,event in invocations.received(row,calls):
            assert event['source']=='AbstractPlayer.useCard' and event['hand_position']['status']=='matched_by_object_identity'
            slot=event['hand_position']['index'];target=event['target'];card=event['card']
            view=row['before']['raw']['game_state']
            assert view['screen_state']['hand'][slot]['uuid']==card['uuid']
            assert target['monster_position']['status']=='matched_by_object_identity'
            index=target['monster_position']['index']
            assert view['combat_state']['monsters'][index]['id']==target['id']
            out.append(dict(source_record=seq,hand_slot=slot,card=card['id'],target_index=index,monster=target['id']))
        return out
    (root/'instructions.json').write_text(json.dumps(dict(seed=seed_num,display_seed=seed,journal=[
        dict(aid=r['aid'],command=r['command'],incidental=incidental(r),hand=r.get('wire_type')=='physical_hand_key',before=project(r['before']['raw']),after=project(r['after']['raw'])) for r in rows])))
    return seed


def run(archive='r6',timeout=2400):
    with tempfile.TemporaryDirectory(prefix='r7-known-retail-',dir='/private/tmp') as temp:
        root=Path(temp);game,args=menu_probe.stage(root);display=instructions(root,archive)
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60']
        source_instance=ROOT/'native_runtime'/f'compact_native_sa_round{ARCHIVES[archive][0]}_unseeded_001'
        target=json.loads((source_instance/'target.json').read_text())
        for rel,m in target['initial_preferences'].items():
            dst=game/rel
            if digest(dst)!=m['initial_sha256']:
                source=Path(m['source']);assert digest(source)==m['initial_sha256'];shutil.copyfile(source,dst)
        shutil.copyfile(HERE/'known_peer.py',root/'peer.py');shutil.copyfile(HERE/'hand_wire.py',root/'hand_wire.py')
        with (root/'log').open('w') as log:
            proc=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
               env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            start=time.monotonic();row={}
            try:
                while proc.poll() is None and time.monotonic()-start<timeout:
                    if (root/'progress.json').exists():
                        row=json.loads((root/'progress.json').read_text())
                        if row['status']!='running':break
                    tail=(root/'log').read_text(errors='replace')[-8000:]
                    peer_error=game/'communication_mod_errors.log'
                    if peer_error.exists() and 'Traceback (most recent call last)' in peer_error.read_text(errors='replace')[-3000:]:break
                    if 'Exception caught' in tail or 'Caused by: java.' in tail or 'Traceback (most recent call last)' in tail:break
                    if time.monotonic()-start>65 and not row and not (root/'commands.jsonl').exists():break
                    time.sleep(.4)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(4)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        raw=(root/'log').read_text(errors='replace');cmds=(root/'commands.jsonl').read_text() if (root/'commands.jsonl').exists() else ''
        if not row or row.get('status')=='running':row.update(status='unexpected_exit')
        row.update(raster_every=60,fixed_clock_hz=60,pixel_divisor=4,reference=archive.upper()+' existing seed',display_seed=display,elapsed=round(time.monotonic()-start,2),log_sha256=hashlib.sha256(raw.encode()).hexdigest(),
                   dispatches=[json.loads(v)['command'] for v in cmds.splitlines() if json.loads(v)['command'] not in ('state','ready')],
                   packets=[json.loads(l) for l in (root/'packets.jsonl').read_text().splitlines()[-24:]] if (root/'packets.jsonl').exists() else [],
                   last_log='\n'.join(raw.splitlines()[-25:]), peer_error=(game/'communication_mod_errors.log').read_text(errors='replace')[-2200:] if (game/'communication_mod_errors.log').exists() else None)
        return row

if __name__=='__main__':
    archive=sys.argv[1] if len(sys.argv)==2 else 'r6'
    r=run(archive);(HERE/('KNOWN.json' if archive=='r6' else 'KNOWN_R4.json')).write_text(json.dumps(r,indent=2)+'\n');print(r['status'],r.get('verified_steps'),r.get('phase'),list(r.get('first_difference',{}))[:8])
