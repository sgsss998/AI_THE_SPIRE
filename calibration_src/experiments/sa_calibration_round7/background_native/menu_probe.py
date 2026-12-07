"""Boot the retail program in an unused, temporary offscreen instance and stop at the main menu."""
from pathlib import Path
import hashlib,json,os,shutil,signal,subprocess,tempfile,time,zipfile
from .offscreen_probe import compile_sources,R6,HERE,ROOT,RETAIL,digest
from .runtime_probe import native

PATCHED={'com/megacrit/cardcrawl/desktop/DesktopLauncher.class','org/lwjgl/opengl/Display.class','org/lwjgl/input/Mouse.class','org/lwjgl/input/Keyboard.class'}
MENU_OBSERVER_SOURCE=HERE/'NativeVisibleMenu.java'


def frozen_menu_observer(freeze):
    """Enable the extra original-only observer when its source belongs to this freeze."""
    relative=MENU_OBSERVER_SOURCE.relative_to(ROOT).as_posix()
    sources=json.loads(freeze.read_bytes())['input_hashes']
    return sources.get(relative)==digest(MENU_OBSERVER_SOURCE)


def stage_menu_observer(root, game):
    classes=root/'menu-observer';classes.mkdir()
    compile_sources(classes,MENU_OBSERVER_SOURCE)
    mod=game/'mods'/'NativeVisibleMenu.jar'
    metadata={
        'modid':'r7visiblemenu', 'name':'R7 Original Menu Observer', 'author_list':['AI_THE_SPIRE'],
        'description':'Read-only original menu capture', 'version':'0.1.0',
        'dependencies':['nativegameoracle'],
    }
    with zipfile.ZipFile(mod,'w',zipfile.ZIP_DEFLATED) as jar:
        jar.writestr(zipfile.ZipInfo('ModTheSpire.json'),json.dumps(metadata,sort_keys=True))
        for file in sorted(classes.rglob('*.class')):
            jar.writestr(zipfile.ZipInfo(file.relative_to(classes).as_posix()),file.read_bytes())
    return mod


def stage(root, *, menu_observer=False):
    game=root/'game';game.mkdir()
    app=R6/'game';source=app/'desktop-1.0.jar'
    assert digest(source)==RETAIL
    for n in ('mods','saves','runs','preferences','betaPreferences','sendToDevs'): (game/n).mkdir()
    for f in ('build.properties','info.displayconfig','twitchconfig.txt'):shutil.copyfile(app/f,game/f)
    for prefs in ('preferences','betaPreferences'):
        for f in (app/prefs).iterdir():
            if f.is_file():shutil.copyfile(f,game/prefs/f.name)
    mods=('BaseMod.jar','CommunicationMod.jar','NativeGameOracle.jar','SettledStateExtension.jar')
    for f in mods:os.symlink(app/'mods'/f,game/'mods'/f)
    if menu_observer:
        mods+=(stage_menu_observer(root,game).name,)
    os.symlink(app/'ModTheSpire.jar',game/'ModTheSpire.jar')
    classes=root/'classes';classes.mkdir();changed=root/'changes';changed.mkdir()
    lib=native(root)
    java,props,classpath=compile_sources(classes,*[HERE/x for x in ('BackgroundApplication.java','PlatformPatch.java','RetailLoader.java')])
    subprocess.run([java,*props,'-cp',classpath,'PlatformPatch',source,classes,changed],check=True,capture_output=True)
    patched_files={p.relative_to(changed).as_posix() for p in changed.rglob('*.class')};assert patched_files==PATCHED
    shutil.copytree(classes/'spire',changed/'spire')
    listing=sorted(p.relative_to(changed).as_posix() for p in changed.rglob('*.class'))
    target=game/'desktop-1.0.jar';subprocess.run(['cp','-c',source,target],check=True)
    target.chmod(0o600)
    subprocess.run(['zip','-q',target,*listing],cwd=changed,check=True)
    with zipfile.ZipFile(target) as z,zipfile.ZipFile(source) as source_z:
        original={a.filename:a.CRC for a in source_z.infolist()};updated={a.filename:a.CRC for a in z.infolist()}
        assert {k for k in original if original[k]!=updated.get(k)}==PATCHED
        assert all(k.startswith('spire/background/') for k in updated.keys()-original.keys())
    home=root/'home';comm=home/'Library/Preferences/ModTheSpire/CommunicationMod';comm.mkdir(parents=True)
    peer=root/'peer.py';shutil.copyfile(HERE/'menu_peer.py',peer)
    (comm/'config.properties').write_text('runAtGameStart=true\nverbose=false\ncommand=/usr/bin/python3 '+str(peer)+' '+str(root)+'\n')
    (root/'tmp').mkdir()
    assert not list((game/'saves').iterdir())
    driver=next((R6/'tmp').glob('*/**/liblwjgl.dylib'))
    loader=root/'loader';loader.mkdir();shutil.copyfile(classes/'RetailLoader.class',loader/'RetailLoader.class')
    args=[java,*props,'-Xmx1200m','-Duser.home='+str(home),'-Djava.io.tmpdir='+str(root/'tmp'),
          '-Dorg.lwjgl.librarypath='+str(driver.parent),'-Dspire.offscreen.library='+str(lib),'-Dspire.offscreen.calibration=true',
          '-cp',str(loader)+':'+str(game/'ModTheSpire.jar'),'RetailLoader',*['mods/'+f for f in mods]]
    return game,args


def run(timeout=95):
    with tempfile.TemporaryDirectory(prefix='r7-private-menu-',dir='/private/tmp') as tmp:
        root=Path(tmp);game,cmd=stage(root);screen=None;pid=None
        with (root/'log').open('w') as log:
            proc=subprocess.Popen(cmd,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                                  env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            pid=proc.pid;start=time.monotonic()
            try:
                while proc.poll() is None and time.monotonic()-start<timeout and not (root/'menu.json').exists():
                    tail=(root/'log').read_text(errors='replace')[-6500:]
                    if 'Caused by: java.' in tail or 'Exception in thread' in tail:break
                    time.sleep(.25)
                if (root/'menu.json').exists():screen=json.loads((root/'menu.json').read_text())
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        raw=(root/'log').read_text(errors='replace')
        fail=[line for line in raw.splitlines() if ('Exception' in line or 'Caused by' in line or 'Error' in line)]
        saves=sorted(x.name for x in (game/'saves').iterdir())
        (HERE/'menu_probe.log').write_text('\n'.join(raw.splitlines()[-100:])+'\n')
        return dict(source_jar=RETAIL,screen=screen,gameplay_run_started=False,passed=bool(screen and not screen['in_game'] and not saves),saves=saves,
                    log_sha256=hashlib.sha256(raw.encode()).hexdigest(),elapsed=round(time.monotonic()-start,2),failures=fail[-8:],end=raw[-900:],pid=pid)
if __name__=='__main__':
    obj=run();(HERE/'MENU.json').write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj))
