from . import survey
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR
from experiments.common_relic193.pools import ROOT
from ...deep_state.fights.original import EXTRA

def run():
    data=survey.campaign;here=survey.HERE
    assert data.sha(JAR)==RETAIL
    ecj,=[r for r in data.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert data.sha(Path(ecj['path']))==ecj['sha256']
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as t:
        d=Path(t);boot=d/'boot';src=d/'HeadlessBoot.java';mark='"characters.AbstractPlayer"'
        extra=(*EXTRA,'actions.common.DiscardAction','actions.common.PlayTopCardAction','cards.green.DaggerThrow','cards.green.Acrobatics','cards.curses.Pain','potions.DistilledChaosPotion','potions.AbstractPotion','monsters.exordium.AcidSlime_S','monsters.exordium.SpikeSlime_M')
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace(mark,','.join('"'+x+'"' for x in extra)+','+mark))
        def do(*args):
            p=subprocess.run([java,*args],cwd=d,capture_output=True,text=True)
            if p.returncode:raise RuntimeError(p.stdout[-400:]+p.stderr[:1100])
            return p.stdout
        do('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,data.HERE/'neow/RetailBox.java',here/'RetailDiscard.java')
        do('-cp',f'{d}:{cp}','HeadlessBoot',JAR,boot)
        output=do('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailDiscard')
    rows=[l.split('\t') for l in output.splitlines() if l.startswith(('DAGGER\t','ACRO\t','PAIN\t','CHAOS\t'))]
    assert len(rows)==6
    data.write(here/'ORIGINAL_QUEUE.json',dict(retail=RETAIL,results=rows,scope='Dagger Throw uses a null visual target during this isolated queue check; Chaos has one living and one dying slime. Potency three and six were separately supplied.'))
    print(rows)
if __name__=='__main__':run()
