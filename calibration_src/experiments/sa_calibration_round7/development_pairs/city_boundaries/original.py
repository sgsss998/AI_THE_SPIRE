from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ...deep_state.fights.original import EXTRA
from .capture import HERE,campaign

def run():
    assert campaign.sha(JAR)==RETAIL
    java=JAR.parent/'jre/bin/java'
    ecj,=[row for row in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in row['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    classes=('powers.ThornsPower','core.CardCrawlGame','audio.SoundMaster','cards.tempCards.Shiv','relics.WristBlade','relics.PenNib','powers.StrengthPower','powers.PenNibPower','powers.GainStrengthPower','powers.SporeCloudPower','powers.VulnerablePower','relics.GremlinHorn','monsters.exordium.Cultist','monsters.exordium.FungiBeast','monsters.city.ShelledParasite')
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as t:
        d=Path(t);boot=d/'boot';src=d/'HeadlessBoot.java'
        marker='"characters.AbstractPlayer"'
        template=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
        src.write_text(template.replace(marker,','.join('"'+x+'"' for x in (*EXTRA,*classes))+','+marker))
        def execute(*args):
            p=subprocess.run([java,*args],cwd=d,text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stdout[-400:]+p.stderr[:1200]+p.stderr[-400:])
            return p.stdout
        execute('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,campaign.HERE/'neow/RetailBox.java',campaign.HERE/'deep_state/fights/DisplayOnly.java',campaign.HERE/'deep_state/fungal_parasite/RetailSpores.java',HERE/'RetailCity.java')
        for name in ('HeadlessBoot','DisplayOnly'):execute('-cp',f'{d}:{cp}',name,JAR,boot)
        out=execute('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailCity')
    checks={parts[0]:[int(i) for i in parts[1:]] for line in out.splitlines() if (parts:=line.split('\t'))[0] in ('SPORES','SPORES_LAST','SHIV','EXCLUSIONS','HORN','THORNS')}
    assert len(checks)==6
    methods={'powers.ThornsPower':('onAttacked',),'powers.RitualPower':('atEndOfTurn',),'actions.unique.PoisonLoseHpAction':('update',),'monsters.exordium.Cultist':('takeTurn',),'cards.curses.Doubt':('triggerOnEndOfTurnForPlayingCard',),'cards.tempCards.Shiv':('<init>','use','upgrade'),'relics.WristBlade':('atDamageModify',),'powers.StrengthPower':('atDamageGive',),'relics.PenNib':('onUseCard',),'powers.PenNibPower':('atDamageGive','onUseCard'),'powers.GainStrengthPower':('atEndOfTurn',),'powers.AbstractPower':('onDeath',),'powers.SporeCloudPower':('onDeath',),'relics.GremlinHorn':('onMonsterDeath',)}
    code=dump(tuple(methods))
    assert all(not k.startswith('onDeath(') for k in code['powers.GainStrengthPower'])
    hashes={cls+'#'+name:sha256('\n'.join(next(v for k,v in code[cls].items() if k.split('(')[0]==name)).encode()).hexdigest() for cls,names in methods.items() for name in names}
    campaign.write(HERE/'ORIGINAL.json',dict(retail=RETAIL,measured=checks,method_sha256=hashes,scope='Original game methods in reconstructed directed states; graphical output suppressed.'))
    print(checks)
if __name__=='__main__':run()
