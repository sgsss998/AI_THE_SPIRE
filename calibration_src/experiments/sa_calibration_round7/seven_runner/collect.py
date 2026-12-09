"""Run one post-freeze original-game observation with a blank seed in the private renderer."""
import argparse,base64,hashlib,json,os,shutil,signal,subprocess,tempfile,time,uuid,sys
from pathlib import Path
from ..background_native import menu_probe
from ..background_native.offscreen_probe import HERE,R6,ROOT,digest
from ..background_native.verify_fresh_offline import config


def initial_profile(game):
    original=json.loads((R6/'target.json').read_text())['initial_preferences']
    for rel,row in original.items():
        if digest(game/rel)==row['initial_sha256']:continue
        source=Path(row['source'])
        if digest(source)!=row['initial_sha256']:raise ValueError('Initial R6 profile differs: '+rel)
        shutil.copyfile(source,game/rel)


def original_save(path):
    data=base64.b64decode(path.read_bytes());key=b'key'
    raw=json.loads(bytes(b^key[j%len(key)] for j,b in enumerate(data)))
    return dict(seed=raw['seed'],seed_set=raw['seed_set'],sha256=digest(path))


def write_json(path,value):
    temp=path.with_name(path.name+'.partial')
    with temp.open('w') as f:
        json.dump(value,f,indent=2)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def validate_inputs(freeze,inventory):
    previous=json.loads(inventory.read_text())
    if isinstance(previous,dict):previous=previous['seeds_u64']
    if not isinstance(previous,list) or not all(type(x) is int for x in previous):
        raise ValueError('Expected an explicit seed inventory')
    return previous


def reserve(freeze,inventory,destination,dev_archive=None):
    freeze=freeze.resolve(strict=True);inventory=inventory.resolve(strict=True);destination=destination.resolve()
    validate_inputs(freeze,inventory)
    declaration=dict(freeze=str(freeze),freeze_sha256=digest(freeze),seed_inventory=str(inventory),
                     seed_inventory_sha256=digest(inventory),seed_argument=None,begun=time.time(),
                     launch_id=str(uuid.uuid4()),renderer=dict(pixel_divisor=4,raster_every=60,fixed_clock_hz=60))
    if dev_archive:
        from ..background_native.known_probe import ARCHIVES
        if dev_archive not in ARCHIVES:raise ValueError('Unknown rehearsal archive')
        declaration['development_archive']=dev_archive
        declaration['seed_argument']='existing historical seed'
    else:
        from ..background_native.adjudicate import validate_freeze
        validate_freeze(freeze,check_runtime=False)
        if menu_probe.frozen_menu_observer(freeze):
            declaration['original_menu_observer']=True
    destination.mkdir(parents=True,exist_ok=False)
    write_json(destination/'START_INPUT.json',declaration)
    return declaration


def collect_owned(destination,declaration):
    freeze=Path(declaration['freeze']);inventory=Path(declaration['seed_inventory'])
    if digest(inventory)!=declaration['seed_inventory_sha256'] or digest(freeze)!=declaration['freeze_sha256']:
        raise ValueError('Reservation inputs changed')
    previous=validate_inputs(freeze,inventory)
    with tempfile.TemporaryDirectory(prefix='r7-fresh-retail-',dir='/private/tmp') as temporary:
        root=Path(temporary);observer=declaration.get('original_menu_observer',False)
        game,args=menu_probe.stage(root,menu_observer=observer);initial_profile(game)
        oracle=destination/'native_oracle';oracle.mkdir()
        shutil.copyfile(Path(__file__).with_name('native_menu.py'),root/'native_menu.py')
        shutil.copyfile(Path(__file__).with_name('native_peer.py'),root/'peer.py');shutil.copyfile(HERE/'hand_wire.py',root/'hand_wire.py')
        launch=declaration['launch_id'];driver=Path(__file__).with_name('native_peer.py')
        policy=dict(**config(),output=str(destination),prior_seeds=previous)
        if observer:
            rules=HERE/'cursor_controls.py'
            shutil.copyfile(rules,root/rules.name)
            policy['original_cursor_controls']=True
            declaration['original_cursor_rules_sha256']=digest(rules)
        if declaration.get('development_archive'):
            from ..background_native.known_probe import instructions,ARCHIVES
            archive=declaration['development_archive']
            policy.update(dev_seed=ARCHIVES[archive][1],dev_display=instructions(root,archive))
        (root/'instructions.json').write_text(json.dumps(policy))
        declaration.update(launch_id=launch,original_policy_sha256=config()['policy_sha256'],peer_sha256=digest(driver),physical_menu_sha256=digest(Path(__file__).with_name('native_menu.py')),
                           original_game=digest(R6/'game/desktop-1.0.jar'),offscreen_game=digest(game/'desktop-1.0.jar'))
        if observer:
            declaration['original_menu_observer_sha256']=digest(game/'mods'/'NativeVisibleMenu.jar')
            declaration['original_menu_observer_source_sha256']=digest(menu_probe.MENU_OBSERVER_SOURCE)
        write_json(destination/'START_INPUT.json',declaration)
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60',
                   '-Dspire.oracle.launch_id='+launch,'-Dspire.oracle.enable=true','-Dspire.oracle.capture.enable=true',
                   '-Dspire.oracle.dir='+str(oracle),'-Dspire.settledstate.enable=true']
        env=dict(os.environ,HOME=str(root/'home'),SPIRE_VALIDATION_LAUNCH_ID=launch,
                 JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home'))
        if digest(freeze)!=declaration['freeze_sha256']:raise ValueError('Freeze file changed during staging')
        with (destination/'original.log').open('w') as log:
            proc=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=env)
            try:
                savefile=game/'saves/THE_SILENT.autosave';saveproof=destination/'AUTOSAVE_SEED.json'
                last_update=time.monotonic();last_size=-1
                while proc.poll() is None and not (destination/'PEER_RESULT.json').exists():
                    if savefile.exists() and not saveproof.exists() and (destination/'SEED.json').exists():
                        try:proof=original_save(savefile)
                        except (ValueError,KeyError,OSError):proof=None
                        if proof:
                            if proof['seed']!=json.loads((destination/'SEED.json').read_text())['seed'] or proof['seed_set'] is not bool(declaration.get('development_archive')):
                                raise ValueError('Original autosave disagrees with the blank seed')
                            saveproof.write_text(json.dumps(proof,indent=2)+'\n')
                    peer_errors=game/'communication_mod_errors.log'
                    if peer_errors.exists() and 'Traceback (most recent call last):' in peer_errors.read_text(errors='replace')[-4000:]:
                        raise RuntimeError(peer_errors.read_text(errors='replace')[-2000:])
                    events=destination/'packets.jsonl';size=events.stat().st_size if events.exists() else 0
                    if size!=last_size:last_size=size;last_update=time.monotonic()
                    if time.monotonic()-last_update>120:raise RuntimeError('No new original observations in 120 seconds')
                    time.sleep(.3)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(3)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                if (game/'communication_mod_errors.log').is_file():shutil.copyfile(game/'communication_mod_errors.log',destination/'peer-errors.log')
    result=destination/'PEER_RESULT.json'
    if not result.exists():raise RuntimeError('Original process ended without recording its terminal status')
    r=json.loads(result.read_text())
    if r['status']=='natural_terminal':
        if not (destination/'AUTOSAVE_SEED.json').exists():raise RuntimeError('Missing original autosave seed receipt')
        if digest(freeze)!=declaration['freeze_sha256']:raise RuntimeError('Frozen version changed')
        r.update(freeze_sha256=declaration['freeze_sha256'],trace_sha256=digest(destination/'ACTIONS.jsonl'),packets_sha256=digest(destination/'packets.jsonl'))
        r['wire_sha256']=digest(destination/'wire.jsonl')
        r['native_logs']={str(p.relative_to(destination)):digest(p) for p in sorted((destination/'native_oracle').rglob('native_oracle.jsonl'))}
        if not r['native_logs']:raise RuntimeError('Missing independent native capture stream')
    write_json(destination/'RESULT.json',r)
    return r['status']

def worker(destination):
    # A second owner can read the log, but cannot issue a duplicate start.
    with (destination/'OWNER.lock').open('x') as marker:
        marker.write(str(os.getpid()))
    declaration=json.loads((destination/'START_INPUT.json').read_text())
    try:
        return collect_owned(destination,declaration)
    except Exception as error:
        if not (destination/'RESULT.json').exists():
            write_json(destination/'RESULT.json',dict(status='incomplete',cause=repr(error),launch_id=declaration['launch_id']))
        raise


def watch(destination):
    declared=destination/'START_INPUT.json'
    if not declared.is_file():raise ValueError('No reserved observation exists; resume never starts a new game')
    while True:
        result=destination/'RESULT.json'
        if result.exists():return json.loads(result.read_text())['status']
        owner=destination/'OWNER.lock'
        if owner.is_file() and owner.read_text().strip():
            try:os.kill(int(owner.read_text()),0)
            except PermissionError:pass  # A watcher may read the run yet have no OS process-control rights.
            except ProcessLookupError:raise RuntimeError('Recorder ended without a seal. The original reservation remains consumed.')
        time.sleep(.4)


def start(freeze,inventory,destination,wait=True,dev_archive=None):
    destination=destination.resolve()
    reserve(freeze,inventory,destination,dev_archive)
    with (destination/'owner.log').open('ab',buffering=0) as stream:
        subprocess.Popen([sys.executable,'-B','-m',__package__+'.collect','--worker','--output',str(destination)],
                         cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
    return watch(destination) if wait else 'recording'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--resume',action='store_true',help='Reconnect to the same recording, including a completed one')
    modes.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--detach',action='store_true',help='Return immediately; the independent original recorder continues')
    parser.add_argument('--freeze',type=Path);parser.add_argument('--prior-seeds',type=Path)
    parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    if args.worker:print(worker(args.output))
    elif args.resume:print(watch(args.output))
    elif args.freeze and args.prior_seeds:print(start(args.freeze,args.prior_seeds,args.output,not args.detach))
    else:parser.error('A new reservation needs both --freeze and --prior-seeds')
