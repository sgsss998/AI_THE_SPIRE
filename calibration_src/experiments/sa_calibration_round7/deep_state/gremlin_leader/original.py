"""Run the original encounter factory, minion assignment, and Strike object targeting headlessly."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from collections import Counter
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.ordinary_reward_hooks193.audit import RETAIL
from experiments.common_relic193.pools import JAR,ROOT
HERE=Path(__file__).resolve().parent

def execute(main_source=None,main_name="RetailGremlins",extra_classes=()):
    java=JAR.parent/'jre/bin/java';assert sha(JAR)==RETAIL
    ecj,=[x for x in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in x['path']]
    assert sha(Path(ecj['path']))==ecj['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    extras=['core.Settings','helpers.MonsterHelper','monsters.AbstractMonster','monsters.MonsterGroup','map.MapRoomNode',
       'powers.AbstractPower','powers.MinionPower','monsters.city.GremlinLeader','cards.AbstractCard','cards.green.Strike_Green',
       'actions.GameActionManager','actions.common.ApplyPowerAction','screens.select.GridCardSelectScreen','relics.PandorasBox',
       *('monsters.exordium.'+i for i in ('GremlinThief','GremlinFat','GremlinWarrior','GremlinTsundere','GremlinWizard'))]
    extras.extend(extra_classes)
    template=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text();mark='"characters.AbstractPlayer"'
    with TemporaryDirectory() as tmp:
        w=Path(tmp);boot=w/'boot';src=w/'HeadlessBoot.java'
        src.write_text(template.replace(mark,','.join('"'+s+'"' for s in extras)+','+mark))
        def do(args):
            p=subprocess.run(args,cwd=w,text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stderr[:1500]+p.stderr[-500:]+'\n'+p.stdout[-1000:])
            return p.stdout
        do([java,'-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',w,src,
            HERE.parent/'fights/DisplayOnly.java',HERE/'ActorShells.java',main_source or HERE/'RetailGremlins.java',HERE.parents[1]/'neow/RetailBox.java'])
        for cls in ('HeadlessBoot','ActorShells'):do([java,'-cp',f'{w}:{cp}',cls,JAR,boot])
        lines=do([java,'-Djava.awt.headless=true','-cp',f'{boot}:{w}:{cp}',main_name])
    return lines

def run():
    lines=execute()
    groups=[l.split('\t')[2].split(',') for l in lines.splitlines() if l.startswith('GROUP\t')];assert len(groups)==32
    write(HERE/'RETAIL.json',dict(jar_sha256=RETAIL,entry_point='MonsterHelper.getEncounter',seeds=list(range(32)),
           groups=groups,same_species=sum(a==b for a,b,_ in groups),strike_object_target_checks=3*len(groups),
           summon_group_references_checked=3*len(groups),actor_constructor='headless identities only'))
if __name__=='__main__':run()
