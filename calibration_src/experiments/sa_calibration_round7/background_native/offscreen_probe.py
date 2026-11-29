"""Start only a headless, windowless LWJGL pixel test. Never start the game or synthesize OS input."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,zipfile
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
R6=ROOT/'native_runtime/compact_native_sa_round6_unseeded_001'
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def compile_sources(folder,*sources):
    inputs=json.loads((ROOT/'native_fixture_work/BUILD.json').read_bytes())['inputs']
    source=next(i for i in inputs if 'ecj-' in i['path'])
    compiler=Path(source['path']);assert digest(compiler)==source['sha256']
    java=R6/'game/jre/bin/java';cp=':'.join(str(R6/'game'/n) for n in ('desktop-1.0.jar','ModTheSpire.jar','mods/CommunicationMod.jar'))
    props=['-Djava.awt.headless=true','-Dapple.awt.UIElement=true']
    result=subprocess.run([java,*props,'-jar',compiler,'-1.8','-nowarn','-proc:none','-cp',cp,'-d',folder,*sources],text=True,capture_output=True)
    if result.returncode:raise RuntimeError(result.stderr or result.stdout)
    return java,props,str(folder)+':'+cp

def run():
    game=R6/'game/desktop-1.0.jar';assert digest(game)==RETAIL
    native=next((R6/'tmp').glob('*/**/liblwjgl.dylib'))
    with zipfile.ZipFile(game) as z:assert digest(native)==hashlib.sha256(z.read('liblwjgl.dylib')).hexdigest()
    with tempfile.TemporaryDirectory() as loc:
        folder=Path(loc);java,props,cp=compile_sources(folder,HERE/'OffscreenProbe.java')
        proc=subprocess.run([java,*props,'-Dorg.lwjgl.librarypath='+str(native.parent),'-cp',cp,'OffscreenProbe'],cwd=folder,
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
    return dict(game_started=False,mac_game_window_created=False,game_jar=RETAIL,driver=digest(native),exit=proc.returncode,
                stdout=proc.stdout.strip(),stderr=proc.stderr.strip(),passed=proc.returncode==0)
if __name__=='__main__':
    result=run();(HERE/'OFFSCREEN.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
