import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
from ...grids import original
from ...campaign import write
from .kernel import HERE
def run():
    root=original.ROOT;jar=original.JAR;java=jar.parent/'jre/bin/java'
    compiler,=[i for i in original.read(root/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in i['path']]
    assert original.sha(Path(compiler['path']))==compiler['sha256']
    cp=f"{jar}:{jar.parent/'ModTheSpire.jar'}"
    boot=(root/'experiments/golden_loot193/HeadlessBoot.java').read_text()
    key='"characters.AbstractPlayer"';extra=['"rooms.MonsterRoom"','"map.MapRoomNode"','"core.Settings"',key]
    assert boot.count(key)==1
    with TemporaryDirectory() as td:
        here=Path(td);b=here/'HeadlessBoot.java';b.write_text(boot.replace(key,','.join(extra)))
        commands=[[java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',here,b,HERE/'RetailEscapeClock.java'],
                  [java,'-cp',f'{here}:{cp}','HeadlessBoot',jar,here/'boot'],
                  [java,'-cp',f"{here/'boot'}:{here}:{cp}",'RetailEscapeClock']]
        for cmd in commands:
            p=subprocess.run(cmd,capture_output=True,text=True)
            if p.returncode:raise RuntimeError((p.stderr+p.stdout)[-2100:])
    records=[]
    for line in p.stdout.splitlines():
        if line.startswith('TICK\t'):
            _,i,bits,active,ends=line.split('\t');records.append(dict(tick=int(i),float_bits=int(bits),is_escaping=active=='true',end_battle_calls=int(ends)))
    assert len(records)==152 and records[-1]==dict(tick=151,float_bits=0,is_escaping=False,end_battle_calls=1)
    assert all(x['is_escaping'] and not x['end_battle_calls'] for x in records[:-1])
    write(HERE/'ORIGINAL_CLOCK.json',dict(jar_sha256=original.sha(jar),hz=60,ticks=records));print(len(records)-1)
if __name__=='__main__':run()
