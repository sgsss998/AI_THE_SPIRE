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
    java=JAR.parent/'jre/bin/java';ecj,=[s for s in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in s['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    classes=['relics.GremlinHorn','cards.colorless.SecretWeapon','cards.green.Strike_Green','cards.green.Survivor','actions.common.DiscardAction','actions.unique.AttackFromDeckToHandAction',
             'monsters.exordium.SlimeBoss','monsters.exordium.SpikeSlime_L','screens.stats.StatsScreen','screens.select.HandCardSelectScreen','cards.green.Predator','monsters.exordium.SpikeSlime_M','powers.DrawCardNextTurnPower']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as t:
        d=Path(t);boot=d/'boot';src=d/'HeadlessBoot.java';mark='"characters.AbstractPlayer"'
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace(mark,','.join('"'+k+'"' for k in (*EXTRA,*classes))+','+mark))
        def call(*args):
            p=subprocess.run([java,*args],cwd=d,text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stdout[-900:]+'\n'+p.stderr[-1800:])
            return p.stdout
        call('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,
             campaign.HERE/'neow/RetailBox.java',HERE/'MuteRunStats.java',HERE/'RetailFollowing.java')
        for m in ('HeadlessBoot','MuteRunStats'):call('-cp',f'{d}:{cp}',m,JAR,boot)
        out=call('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailFollowing')
    measurements=[l.split('\t') for l in out.splitlines() if l.startswith(('DRAW\t','SPLIT\t','DISCARD\t','HORN\t','HORN_REJECT\t','PREDATOR\t'))]
    assert len(measurements)==11
    specs=[('cards.colorless.SecretWeapon','use','AttackFromDeckToHandAction'),('actions.unique.AttackFromDeckToHandAction','update','removeCard'),
           ('monsters.exordium.SlimeBoss','takeTurn','SuicideAction'),('actions.common.SuicideAction','update','die(Z)'),
           ('monsters.AbstractMonster','die','onMonsterDeath'),('relics.GremlinHorn','onMonsterDeath','DrawCardAction'),
           ('actions.unique.PoisonLoseHpAction','update','HP_LOSS'),('cards.curses.AscendersBane','<init>','isEthereal'),('cards.green.Survivor','use','DiscardAction'),
           ('actions.common.DiscardAction','update','moveToDiscardPile'),('cards.CardGroup','moveToDiscardPile','discard('),
           ('cards.green.Predator','use','DrawCardNextTurnPower')]
    methods={}
    for kind,method,term in specs:
        code=dump((kind,))[kind];body=next(v for k,v in code.items() if k.split('(')[0]==method and any(term in ln for ln in v))
        methods[kind+'#'+method]=sha256('\n'.join(body).encode()).hexdigest()
    spawn=campaign.HERE/'double_split/RETAIL.json'
    campaign.write(HERE/'ORIGINAL.json',dict(retail=RETAIL,checks=measurements,method_sources=methods,
                  separate_original_spawn_positions_sha256=campaign.sha(spawn),scope='Headless directed methods; statistics and visual layout suppressed'))
    print(measurements,flush=True)
if __name__=='__main__':run()
