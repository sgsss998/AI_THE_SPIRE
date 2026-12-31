"""Stage an isolated, verified curse-observation extension on the original local game."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from ...background_native import menu_probe
from ...background_native.offscreen_probe import ROOT,compile_sources,digest

HERE = Path(__file__).resolve().parent
SOURCE = ROOT / 'native_settled_state_work/src/settledstate'
PINS = {'StatePatches.java':'dce9b7fa8c68daafaca1df68dd3d84f4017a3e685de4b7b34b9462a86edcd92f',
        'SettledStateExtension.java':'5dfdea1e063ba344be9fc635514c71a26d7b34633972f6fa5174f9b24cee90f9'}
JAR = '2c320c05a7e5177f1ef3e11c66c697f89a21c39e76f3b4ae27a8d85a370bbc46'

def amend(text,original,replacement):
    if text.count(original)!=1: raise ValueError('Unexpected observer source')
    return text.replace(original,replacement)

def stage(root):
    game,args = menu_probe.stage(root)
    old = game/'mods/SettledStateExtension.jar'
    if digest(old)!=JAR: raise ValueError('Unexpected original observer')
    src=root/'observer-src'
    out=root/'observer-build'
    src.mkdir()
    out.mkdir()
    sources=[]
    for name,signature in PINS.items():
        path=SOURCE/name
        if digest(path)!=signature: raise ValueError('Observer source changed')
        content=path.read_text()
        if name=='StatePatches.java':
            anchor='signature(b,descriptor);b.insertAfter('
            content=amend(content,anchor,'signature(b,descriptor);((CtConstructor)b).insertBeforeBody("{ settledstate.CharmReceipt.before($0,$1); }");b.insertAfter(')
        else:
            anchor='long token=MACHINE.created(((AbstractGameEffect)object).isDone);'
            content=amend(content,anchor,'''if(CharmReceipt.completed(object,card)) {
                Effect acknowledged=new Effect(0,card);
                acknowledged.complete=true;
                effects.put(object,acknowledged);changed();return;
            }
            '''+anchor)
        (src/name).write_text(content)
        sources.append(src/name)
    compile_sources(out,*sources,HERE/'CharmReceipt.java',*[q for q in sorted(SOURCE.glob('*.java')) if q.name not in PINS])
    new=game/'mods/R7VerifiedCharm.jar'
    with ZipFile(old) as base, ZipFile(new,'x') as jar:
        for name in sorted(set(base.namelist())|{p.relative_to(out).as_posix() for p in out.rglob('*.class')}):
            if name.endswith('/'):continue
            f=out/name
            data=f.read_bytes() if f.is_file() else base.read(name)
            jar.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    args[args.index('mods/SettledStateExtension.jar')]='mods/R7VerifiedCharm.jar'
    return game,args
