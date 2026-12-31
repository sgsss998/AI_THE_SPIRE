from pathlib import Path
from ..gremlin_leader.original import execute
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent


def run():
    classes=('helpers.MonsterHelper','monsters.city.BronzeAutomaton','monsters.city.BronzeOrb','actions.common.SpawnMonsterAction')
    code=dump(classes)
    factory=next(lines for name,lines in code[classes[0]].items() if name.startswith('getEncounter('))
    index=next(i for i,s in enumerate(factory) if 'BronzeAutomaton.<init>' in s)
    assert 'MonsterGroup.<init>(Lcom/megacrit/cardcrawl/monsters/AbstractMonster;)V' in factory[index+1] and 'ARETURN' in factory[index+2]
    turns=code[classes[1]]['takeTurn()V']
    spawn=[turns[i-3:i+4] for i,s in enumerate(turns) if 'BronzeOrb.<init>' in s]
    assert len(spawn)==2 and 'LDC -300.0' in spawn[0][0] and 'LDC 200.0' in spawn[1][0]
    assert all('SpawnMonsterAction.<init>' in chunk[-2] for chunk in spawn)
    output=execute(HERE/'RetailBronze.java','RetailBronze',classes[1:])
    assert 'ORDER\tBoss\tLeftOrb,Boss,RightOrb\t4' in output
    write(HERE/'RETAIL.json',dict(jar_sha256=RETAIL,encounter_construction=factory[index-3:index+3],summon_actions=spawn,
          actual_order_before=['BronzeAutomaton'],actual_order_after=['Left BronzeOrb','BronzeAutomaton','Right BronzeOrb'],
          identity_target_checks=4,original_methods=['SpawnMonsterAction.update','MonsterGroup.addMonster','Strike_Green.use'],
          scope='Map-room and actor shells, constructor coordinates from original turn; stop each original spawn after insertion.'))


if __name__=='__main__':run()
