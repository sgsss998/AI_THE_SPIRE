"""Compare the encounter's original powers, settled death trigger, damage multiplier and ending guard."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from ..fights.original import EXTRA
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.ordinary_reward_hooks193.audit import RETAIL
from experiments.common_relic193.pools import JAR,ROOT
HERE=Path(__file__).resolve().parent

def run():
    java=JAR.parent/'jre/bin/java';assert sha(JAR)==RETAIL
    ecj,=[x for x in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in x['path']]
    assert sha(Path(ecj['path']))==ecj['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    extra=[*EXTRA,'core.CardCrawlGame','audio.SoundMaster','monsters.exordium.FungiBeast','monsters.city.ShelledParasite',
           'powers.SporeCloudPower','powers.PlatedArmorPower','powers.VulnerablePower']
    template=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text();mark='"characters.AbstractPlayer"'
    with TemporaryDirectory() as tmp:
        w=Path(tmp);boot=w/'boot';src=w/'HeadlessBoot.java'
        src.write_text(template.replace(mark,','.join('"'+s+'"' for s in extra)+','+mark))
        def do(args):
            p=subprocess.run(args,cwd=w,text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stderr[:1500]+p.stderr[-500:]+'\n'+p.stdout[-1000:])
            return p.stdout
        do([java,'-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',w,src,
            HERE.parent/'fights/DisplayOnly.java',HERE/'RetailSpores.java',HERE.parents[1]/'neow/RetailBox.java'])
        for cls in ('HeadlessBoot','DisplayOnly'):do([java,'-cp',f'{w}:{cp}',cls,JAR,boot])
        lines=do([java,'-Djava.awt.headless=true','-cp',f'{boot}:{w}:{cp}','RetailSpores'])
    assert 'CHECK\t14\t14\t2\t21\t31\t0' in lines
    write(HERE/'RETAIL.json',dict(jar_sha256=RETAIL,plated_armor=14,starting_block=14,
        player_vulnerable=2,original_damage=[21,31],vulnerable_actions_with_both_enemies_dead=0))
if __name__=='__main__':run()
