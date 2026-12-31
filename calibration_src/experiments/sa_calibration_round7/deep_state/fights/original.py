from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.common_relic193.pools import JAR,ROOT
from experiments.sa_calibration_round6.reference import read,sha
from experiments.ordinary_reward_hooks193.audit import RETAIL

HERE=Path(__file__).resolve().parent
CARDS=('green.Strike_Green','green.Defend_Green','green.Neutralize','green.Survivor','curses.AscendersBane',
       'status.Burn','status.Dazed','status.Slimed','status.Wound','status.VoidCard')
POWERS=('Surrounded','Vulnerable','Frail','Weak','Strength','Artifact','BeatOfDeath')
EXTRA=('cards.AbstractCard','cards.CardGroup','helpers.CardLibrary','unlock.UnlockTracker','core.Settings','monsters.AbstractMonster',
       'monsters.MonsterGroup','map.MapRoomNode','powers.AbstractPower','stances.AbstractStance','stances.NeutralStance',
       'monsters.ending.SpireShield','monsters.ending.SpireSpear','monsters.ending.CorruptHeart','relics.PandorasBox',
       'screens.select.GridCardSelectScreen','actions.GameActionManager','actions.common.ApplyPowerAction','ui.panels.EnergyPanel','cards.DamageInfo',
       'vfx.AbstractGameEffect','vfx.combat.HeartMegaDebuffEffect','vfx.combat.BloodShotEffect','vfx.combat.ViceCrushEffect',
       'vfx.combat.HeartBuffEffect','vfx.BorderFlashEffect')
def original(cases):
    java=JAR.parent/'jre/bin/java'
    assert sha(JAR)==RETAIL
    ecj,=[s for s in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in s['path']]
    assert sha(Path(ecj['path']))==ecj['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    extra=(*EXTRA,*('cards.'+c for c in CARDS),*('powers.'+c+'Power' for c in POWERS))
    template=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
    mark='"characters.AbstractPlayer"'
    with TemporaryDirectory() as tmp:
        w=Path(tmp);boot=w/'boot';src=w/'HeadlessBoot.java'
        src.write_text(template.replace(mark,','.join('"'+s+'"' for s in extra)+','+mark))
        def invoke(args):
            p=subprocess.run(args,cwd=w,text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stderr[:900]+p.stderr[-500:]+'\n'+p.stdout[-1200:])
            return p.stdout
        invoke([java,'-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',w,src,
                HERE/'DisplayOnly.java',HERE/'RetailFight.java',HERE.parents[1]/'neow/RetailBox.java'])
        invoke([java,'-cp',f'{w}:{cp}','HeadlessBoot',JAR,boot])
        invoke([java,'-cp',f'{w}:{cp}','DisplayOnly',JAR,boot])
        return invoke([java,'-Djava.awt.headless=true','-cp',f'{boot}:{w}:{cp}','RetailFight',
                       *(str(x) for case in cases for x in case)])

if __name__=='__main__':print(original([(cl,35,floor,p) for cl,floor in [('elites',5),('heart',6)] for p in ('pass','left','right')]))
