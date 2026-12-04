from pathlib import Path
from ..gremlin_leader.original import execute
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent

def run():
    classes=('actions.unique.SummonGremlinAction','monsters.city.GremlinLeader','monsters.exordium.GremlinWizard')
    m=dump(classes)
    summon=m[classes[0]]
    update='\n'.join(summon['update()V'])
    assert update.index('SummonGremlinAction.getSmartPosition')<update.index('MonsterGroup.addMonster')
    wizard='\n'.join(m[classes[2]]['<init>(FF)V']);assert 'LDC 35.0\n20: FSUB' in wizard
    coords='\n'.join(m[classes[1]]['<clinit>()V']);assert 'LDC -366.0' in coords and 'LDC -170.0' in coords
    output=execute(HERE/'RetailSummons.java','RetailSummons',(classes[0],))
    assert 'ORDER\tnewFat,oldFat,oldWizard,newWarrior,leader\t0,3,4' in output
    write(HERE/'RETAIL.json',dict(jar_sha256=RETAIL,methods=['SummonGremlinAction.identifySlot','SummonGremlinAction.getSmartPosition',
          'MonsterGroup.addMonster'],summoned_original_slots=[0,1],original_objects=['newFat','oldFat','oldWizard','newWarrior','leader'],
          live_positions=[0,3,4]))
if __name__=='__main__':run()
