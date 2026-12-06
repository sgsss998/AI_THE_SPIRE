from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round6.reference import read,sha

HERE=Path(__file__).resolve().parent

def check():
    dum=dump(('rooms.CampfireUI','relics.CoffeeDripper'))
    method=next(v for k,v in dum['rooms.CampfireUI'].items() if k.startswith('initializeButtons'))
    text='\n'.join(method)
    assert text.index('NEW com.megacrit.cardcrawl.ui.campfire.RestOption')<text.index('NEW com.megacrit.cardcrawl.ui.campfire.SmithOption')
    assert 'AbstractRelic.canUseCampfireOption' in text and 'AbstractCampfireOption.usable:Z' in text
    java=JAR.parent/'jre/bin/java'
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(compiler['path']))==compiler['sha256']
    mod=JAR.parent/'mods/CommunicationMod.jar'
    cp=':'.join(map(str,(JAR,JAR.parent/'ModTheSpire.jar',mod,JAR.parent/'mods/BaseMod.jar')))
    extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','helpers.CardLibrary','unlock.UnlockTracker',
           'relics.PandorasBox','screens.select.GridCardSelectScreen','core.Settings','helpers.ImageMaster','map.MapRoomNode','rooms.CampfireUI','rooms.AbstractRoom','rooms.RestRoom',
           'ui.campfire.AbstractCampfireOption','ui.campfire.RestOption','ui.campfire.SmithOption','ui.campfire.RecallOption','relics.CoffeeDripper')
    boot=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
    marker='"characters.AbstractPlayer"'
    with TemporaryDirectory() as temp:
        work=Path(temp);src=work/'HeadlessBoot.java'
        src.write_text(boot.replace(marker,','.join('"'+s+'"' for s in extra)+','+marker))
        b=subprocess.run([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',work,
                          src,HERE.parent/'neow/RetailBox.java',HERE/'RetailChoices.java'],capture_output=True,text=True)
        if b.returncode:raise RuntimeError(b.stderr+b.stdout)
        subprocess.run([java,'-cp',f'{work}:{cp}','HeadlessBoot',JAR,work/'boot'],check=True,capture_output=True)
        p=subprocess.run([java,'-cp',f"{work/'boot'}:{work}:{cp}",'RetailChoices'],text=True,capture_output=True,cwd=work)
        if p.returncode:raise RuntimeError(p.stderr[-1800:]+p.stdout[-200:])
    assert 'ORIGINAL rest,smith,recall -> smith,recall' in p.stdout.splitlines()
    return dict(original_jar=sha(JAR),bridge_jar=sha(mod),without_dripper=['rest','smith','recall'],with_dripper=['smith','recall'])


if __name__=='__main__':print(check())
