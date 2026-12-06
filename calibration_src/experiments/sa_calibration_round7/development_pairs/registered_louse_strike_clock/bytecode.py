"""Check which original class owns corpse cleanup for both louse species."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import subprocess
from experiments.ordinary_reward_hooks193.audit import ARCHIVE,JAR
from ..registered_round23_corpse_clock.original import files
from .original import HERE
def run():
    jar=JAR;cli=[str(jar.parent/'jre/bin/java'),'-cp',str(ARCHIVE/'oracle_work/tools/classes')+':'+str(jar.parent/'ModTheSpire.jar'),'DumpNativeBytecode',str(jar)]
    root='com.megacrit.cardcrawl.monsters.';result={}
    for c in ('AbstractMonster','exordium.LouseNormal','exordium.LouseDefensive'):
        classname=root+c
        raw=subprocess.run(cli+[classname],check=True,stdout=subprocess.PIPE,text=True).stdout
        methods=[m for m in raw.split('\nMETHOD ') if m]
        if c=='AbstractMonster':
            found=[m for m in methods if 'AbstractMonster.deathTimer:F' in m and 'ArrayList.clear:()V' in m]
            if not found:
                found=[m for m in methods if 'deathTimer' in m and 'ArrayList.clear' in m]
            assert len(found)==1,[m.splitlines()[0] for m in methods if 'deathTimer' in m]
            m=found[0];terms=[ln for ln in m.splitlines() if any(v in ln for v in ('deathTimer','getDeltaTime','isDead:','powers:','ArrayList.clear'))]
            assert any('powers' in ln for ln in terms) and any('isDead' in ln for ln in terms)
            result['cleanup']={'method':m.splitlines()[0],'instructions':terms,'method_dump':sha256(m.encode()).hexdigest()}
            name=m.splitlines()[0].split('(')[0].split()[-1]
        else:
            headings=[m.splitlines()[0] for m in methods]
            assert not any(x.split('(')[0].split()[-1]==name for x in headings),headings
            result[c]={'inherits_cleanup':True,'declared_methods':headings}
        with ZipFile(jar) as z:result.setdefault('class_sha256',{})[classname]=sha256(z.read(classname.replace('.','/')+'.class')).hexdigest()
    files.write(HERE/'BYTECODE.json',result);print(result['cleanup']['method'],flush=True)
if __name__=='__main__':run()
