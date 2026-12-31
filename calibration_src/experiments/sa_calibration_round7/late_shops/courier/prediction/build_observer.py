import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,read,write,ROOT
HERE=Path(__file__).parent

def run():
    java=JAR.parent/'jre/bin/java';compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(JAR)==RETAIL and sha(Path(compiler['path']))==compiler['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    meta=dict(modid='r7couriertrace',name='A20 Courier purchase observer',author_list=['R7 calibration'],description='Read pre-purchase RNG and card pools.',version='1.0.0',mts_version='3.30.3')
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        result=subprocess.run([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,HERE/'CourierTrace.java',HERE/'CourierSnapshot.java'],text=True,capture_output=True)
        if result.returncode:raise RuntimeError(result.stderr)
        entries={p.relative_to(tmp).as_posix():p.read_bytes() for p in sorted(tmp.rglob('*.class'))}
        entries['ModTheSpire.json']=json.dumps(meta,indent=2).encode()
        with ZipFile(HERE/'courier-observer.jar','w') as out:
            for name,data in entries.items():
                i=ZipInfo(name);i.compress_type=ZIP_DEFLATED;out.writestr(i,data)
    write(HERE/'OBSERVER.json',dict(sha256=sha(HERE/'courier-observer.jar'),sources={p.name:sha(p) for p in (HERE/'CourierTrace.java',HERE/'CourierSnapshot.java')},
             classes=sorted(entries),game_jar=RETAIL,observer_property='r7.courier.trace'))
if __name__=='__main__':run()
