from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from experiments.common_relic193.pools import JAR,ROOT
from experiments.sa_calibration_round6.reference import read,sha

HERE=Path(__file__).resolve().parent


def original_heal(cases):
    applicable=[b for r in cases if r['source']=='BONFIRE_SPIRITS' for b in r['branches'] if b['tier']!='curse']
    tests=[(b['tier'],int(b['before'][0]),int(b['before'][1])) for b in applicable]
    tests.extend((tier,37,66) for tier in ('basic','common','special','uncommon','rare'))
    java=JAR.parent/'jre/bin/java'
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(compiler['path']))==compiler['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','helpers.CardLibrary','unlock.UnlockTracker',
           'relics.PandorasBox','screens.select.GridCardSelectScreen','core.Settings','events.AbstractEvent','events.AbstractImageEvent',
           'events.GenericEventDialog','events.shrines.Bonfire')
    boot=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
    mark='"characters.AbstractPlayer"'
    with TemporaryDirectory() as temp:
        tmp=Path(temp)
        src=tmp/'HeadlessBoot.java'
        src.write_text(boot.replace(mark,','.join('"'+s+'"' for s in extra)+','+mark))
        build=subprocess.run([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,
                              src,HERE.parents[1]/'neow/RetailBox.java',HERE/'SacrificePlayer.java',HERE/'RetailSacrifice.java'],text=True,capture_output=True)
        if build.returncode:raise RuntimeError(build.stderr+build.stdout)
        subprocess.run([java,'-cp',f'{tmp}:{cp}','HeadlessBoot',JAR,tmp/'boot'],check=True,capture_output=True)
        run=subprocess.run([java,'-cp',f"{tmp/'boot'}:{tmp}:{cp}",'RetailSacrifice',*[str(field) for r in tests for field in r]],
                           capture_output=True,text=True)
        if run.returncode:raise RuntimeError(run.stderr[-1500:]+run.stdout[-100:])
    results=[line.split('\t')[1:] for line in run.stdout.splitlines() if line.startswith('GAIN\t')]
    assert len(results)==len(tests)
    for (name,hp,mx,heal,plus),case in zip(results[:len(applicable)],applicable,strict=True):
        assert name.lower()==case['tier'] and (int(hp),int(mx))==tuple(case['after'][:2])
        case['original_heal_call']=int(heal)
        case['original_maxhp_call']=int(plus)
    return [dict(tier=r[0],result_hp=int(r[1]),result_maximum=int(r[2]),heal_argument=int(r[3]),increase_maximum_argument=int(r[4])) for r in results[-5:]]
