from pathlib import Path
import json,subprocess,tempfile
from .offscreen_probe import compile_sources,R6,HERE,RETAIL,digest

def native(folder):
    lib=folder/'libbackground.dylib'
    subprocess.run(['clang','-arch','x86_64','-Wno-deprecated-declarations','-dynamiclib',HERE/'offscreen_context.c','-framework','OpenGL','-o',lib],check=True)
    return lib

def run(scale=1):
    assert digest(R6/'game/desktop-1.0.jar')==RETAIL
    driver=next((R6/'tmp').glob('*/**/liblwjgl.dylib'))
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp);lib=native(folder)
        java,props,cp=compile_sources(folder,HERE/'BackgroundApplication.java',HERE/'RuntimeProbe.java')
        cmd=[java,*props,'-Dorg.lwjgl.librarypath='+str(driver.parent),'-Dspire.offscreen.library='+str(lib),'-Dspire.offscreen.pixelDivisor='+str(scale),'-cp',cp,'RuntimeProbe']
        ret=subprocess.run(cmd,cwd=folder,text=True,capture_output=True,timeout=45)
    return dict(game_started=False,passed=ret.returncode==0 and 'DISPOSED' in ret.stdout,code=ret.returncode,stdout=ret.stdout.strip(),stderr=ret.stderr.strip())
if __name__=='__main__':
    obj=run();(HERE/'RUNTIME.json').write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj))
