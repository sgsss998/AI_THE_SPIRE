from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from experiments.sa_calibration_round6.reference import write
from ..deep_state.gremlin_leader.original import execute
from .evidence import HERE
ACTORS=('SlimeBoss','SpikeSlime_L','AcidSlime_L','SpikeSlime_M','AcidSlime_M')
def run():
    classes=tuple('monsters.exordium.'+c for c in ACTORS)+('actions.common.SpawnMonsterAction','actions.common.SuicideAction','potions.FirePotion')
    methods=dump(classes);source={}
    for c in classes[:3]:
        code=methods[c]['takeTurn()V'];parts=[]
        for i,s in enumerate(code):
            if 'SpawnMonsterAction.<init>' in s:parts.append(code[i-26:i+2])
        assert len(parts)==2 and any('SuicideAction.<init>' in s for s in code)
        source[c]=parts
    assert all(any(expected in s for s in part) for expected,part in zip(('LDC -385.0','LDC 120.0'),source[classes[0]]))
    for c in classes[1:3]:
        assert all(any('LDC 134.0' in s for s in p) for p in source[c])
        assert any('FSUB' in s for s in source[c][0]) and any('FADD' in s for s in source[c][1])
    out=execute(HERE/'RetailSlimes.java','RetailSlimes',classes+('potions.AbstractPotion',))
    assert out.count('SM0,SL,SM1,AM0,BOSS,AL,AM1\t8')==2,out
    write(HERE/'RETAIL.json',dict(jar=RETAIL,spawns=source,checks=out.splitlines(),card_and_potion_targets=16,scope='Original SpawnMonsterAction.update and original card/potion use object identity in both split orders. Constructor display and initial RNG bypassed.'))
if __name__=='__main__':run()
