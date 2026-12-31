from pathlib import Path
from ..gremlin_leader.original import execute
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent

def run():
    classes=('helpers.MonsterHelper','monsters.city.TheCollector','monsters.city.TorchHead','actions.common.SpawnMonsterAction')
    original=dump(classes)
    encounter=next(lines for n,lines in original[classes[0]].items() if n.startswith('getEncounter('))
    i=next(i for i,s in enumerate(encounter) if 'TheCollector.<init>' in s)
    assert 'MonsterGroup.<init>(Lcom/megacrit/cardcrawl/monsters/AbstractMonster;)V' in encounter[i+1]
    constructor=original[classes[1]]['<init>()V'];turn=original[classes[1]]['takeTurn()V']
    x=next(i for i,s in enumerate(constructor) if 'TheCollector.spawnX' in s)
    y=next(i for i,s in enumerate(turn) if 'TorchHead.<init>' in s)
    assert 'LDC -100.0' in constructor[x-1] and any('LDC -185.0' in s for s in turn[y-10:y])
    assert any('SpawnMonsterAction.<init>' in s for s in turn[y:y+20])
    text=execute(HERE/'RetailCollector.java','RetailCollector',classes[1:])
    assert 'ORDER\tBoss\tFarHead,NearHead,Boss\t4' in text
    write(HERE/'RETAIL.json',dict(jar_sha256=RETAIL,encounter=encounter[i-3:i+3],starting_x=[60],summons_x=[-100,-285],
         order=['far_torch','near_torch','collector'],object_identity_tests=4,spawn_interval=turn[y-10:y+14],
         game_methods=['SpawnMonsterAction.update','MonsterGroup.addMonster','Strike_Green.use']))
if __name__=='__main__':run()
