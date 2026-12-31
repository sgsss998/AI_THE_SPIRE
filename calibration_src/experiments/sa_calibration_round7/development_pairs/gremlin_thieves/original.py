"""Run directed original combat callbacks headlessly and pin the implementing retail methods."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ...deep_state.fights.original import EXTRA
from ... import campaign

HERE=Path(__file__).resolve().parent
METHODS={
    'cards.green.SneakyStrike#use':['DamageAction','GainEnergyIfDiscardAction'],
    'actions.unique.GainEnergyIfDiscardAction#update':['totalDiscardedThisTurn','gainEnergy'],
    'cards.green.DaggerSpray#use':['DamageAllEnemiesAction'],
    'powers.CorpseExplosionPower#onDeath':['maxHealth','THORNS','createDamageMatrix'],
    'powers.AngryPower#onAttacked':['HP_LOSS','THORNS','StrengthPower','addToTop'],
    'actions.common.ApplyPowerAction#update':['isDeadOrEscaped','isDone'],
    'core.AbstractCreature#isDeadOrEscaped':['isDying'],
    'powers.PoisonPower#atStartOfTurn':['PoisonLoseHpAction'],
    'actions.unique.PoisonLoseHpAction#update':['HP_LOSS','damage','amount'],
    'powers.NoxiousFumesPower#atStartOfTurnPostDraw':['isDying','PoisonPower'],
    'monsters.AbstractMonster#updateDeathAnimation':['isDead','powers','clear'],
    'monsters.exordium.Looter#die':['stolenGold','addStolenGoldToRewards'],
}
def run():
    java=JAR.parent/'jre/bin/java'
    assert campaign.sha(JAR)==RETAIL
    ecj,=[s for s in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in s['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    extra=(*EXTRA,'powers.StrengthPower','powers.AngryPower','powers.PoisonPower','powers.CorpseExplosionPower','powers.NoxiousFumesPower',
           'monsters.city.Mugger','monsters.exordium.Looter','monsters.exordium.GremlinWarrior','monsters.exordium.GremlinFat',
           'monsters.exordium.GremlinTsundere','monsters.exordium.GremlinThief','cards.green.SneakyStrike','cards.green.DaggerSpray','vfx.combat.DaggerSprayEffect',
           'actions.unique.PoisonLoseHpAction','actions.common.ApplyPowerAction')
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        d=Path(tmp);boot=d/'boot'
        src=d/'HeadlessBoot.java';mark='"characters.AbstractPlayer"'
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace(mark,','.join('"'+n+'"' for n in extra)+','+mark))
        def launch(*args):
            task=subprocess.run([java,*args],cwd=d,capture_output=True,text=True)
            if task.returncode:raise RuntimeError(task.stdout[-1000:]+'\n'+task.stderr[-1700:])
            return task.stdout
        launch('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,
               campaign.HERE/'deep_state/fights/DisplayOnly.java',campaign.HERE/'neow/RetailBox.java',HERE/'RetailCombatRules.java',HERE/'DaggerGraphics.java')
        for tool in ('HeadlessBoot','DisplayOnly','DaggerGraphics'):launch('-cp',f'{d}:{cp}',tool,JAR,boot)
        lines=launch('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailCombatRules').splitlines()
    rows=[line.split('\t') for line in lines if line.startswith(('POISON\t','BLAST\t','ANGER\t','SPRAY\t','FUMES\t'))]
    assert len(rows)==10
    fields={}
    for selector,required in METHODS.items():
        lines=next(iter(dump((selector,))[selector.split('#')[0]].values()))
        assert all(any(needle in line for line in lines) for needle in required),selector
        fields[selector]=dict(bytecode_sha256=sha256('\n'.join(lines).encode()).hexdigest(),checks=required)
    campaign.write(HERE/'ORIGINAL.json',dict(original_jar=RETAIL,directed_callbacks=rows,retail_methods=fields,
                  source='Original retail combat methods, headless with graphics and setup replaced',game_patch=False))
    print(rows)
if __name__=='__main__':run()
