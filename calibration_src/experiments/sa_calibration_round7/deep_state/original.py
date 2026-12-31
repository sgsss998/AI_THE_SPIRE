from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round6.reference import read,sha

HERE=Path(__file__).resolve().parent


def check():
    code=dump(('characters.AbstractPlayer','ui.panels.PotionPopUp','monsters.AbstractMonster','powers.IntangiblePlayerPower'))
    action='\n'.join(code['characters.AbstractPlayer']['playCard()V'])
    assert all(t in action for t in ('Surrounded','hoveredMonster','flipHorizontal:Z'))
    types=','.join(m for m,lines in code['ui.panels.PotionPopUp'].items() if any('flipHorizontal:Z' in line for line in lines))
    assert types
    java=JAR.parent/'jre/bin/java'
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(compiler['path']))==compiler['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','helpers.CardLibrary','unlock.UnlockTracker',
           'relics.PandorasBox','screens.select.GridCardSelectScreen','core.Settings','monsters.AbstractMonster','monsters.ending.SpireShield',
           'monsters.ending.SpireSpear','powers.AbstractPower','powers.SurroundedPower','powers.IntangiblePlayerPower','stances.AbstractStance','stances.NeutralStance')
    boot=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
    mark='"characters.AbstractPlayer"'
    with TemporaryDirectory() as tmp:
        w=Path(tmp);src=w/'HeadlessBoot.java'
        src.write_text(boot.replace(mark,','.join('"'+s+'"' for s in extra)+','+mark))
        b=subprocess.run([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',w,src,
                          HERE.parent/'neow/RetailBox.java',HERE/'RetailFacing.java'],capture_output=True,text=True)
        if b.returncode:raise RuntimeError(b.stderr+b.stdout)
        subprocess.run([java,'-cp',f'{w}:{cp}','HeadlessBoot',JAR,w/'boot'],check=True,capture_output=True)
        p=subprocess.run([java,'-cp',f"{w/'boot'}:{w}:{cp}",'RetailFacing'],text=True,capture_output=True,cwd=w)
        if p.returncode:raise RuntimeError(p.stderr[-1500:]+p.stdout[-150:])
    truth={}
    for l in p.stdout.splitlines():
        if not l.startswith('DMG\t'):continue
        face,i,cap,base,n=map(int,l.split('\t')[1:]);truth[(face,i,cap,base)]=n
        assert n==(1 if cap else int(base*(1 if face==i else 1.5)))
    assert len(truth)==32
    return truth


if __name__=='__main__':print(len(check()))
