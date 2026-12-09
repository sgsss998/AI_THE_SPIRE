from pathlib import Path
from ..gremlin_leader.original import execute
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent

def run():
    c='monsters.beyond.Darkling';d=dump((c,))[c]
    dmg=d['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V']
    assert any('PUTFIELD' in s and 'halfDead' in s for s in dmg)
    assert any('AbstractPower.onDeath' in s for s in dmg) and any('ArrayList.clear' in s for s in dmg)
    assert 'ICONST_5' in d['getMove(I)V'][4]
    result=execute(HERE/'RetailRegrow.java','RetailRegrow',(c,'actions.common.HealAction','actions.utility.SFXAction'))
    healed=[list(map(int,ln.split('\t')[1:])) for ln in result.splitlines() if ln.startswith('REGROW\t')]
    assert healed==[[52,26],[55,27],[56,28]]
    write(HERE/'RETAIL.json',dict(jar_sha256=RETAIL,original_targetable_both_states=True,original_revive_heals=healed,
          inspected=['Darkling.damage','Darkling.getMove'],executed=['AbstractCreature.isDeadOrEscaped','Darkling.takeTurn','HealAction.<init>']))
if __name__=='__main__':run()
