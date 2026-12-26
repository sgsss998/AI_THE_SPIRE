from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR
from experiments.sa_calibration_round6.reference import sha,write
from ..deep_state.gremlin_leader.original import execute
from .evidence import HERE
from .original import ACTORS
if __name__=='__main__':
    mod=JAR.parent/'mods/CommunicationMod.jar'
    out=execute(HERE/'RetailCommand.java','RetailCommand',tuple('monsters.exordium.'+n for n in ACTORS)+('potions.AbstractPotion','potions.FirePotion','ui.panels.EnergyPanel','cards.CardQueueItem'))
    witnesses=[line.split('\t')[1:] for line in out.splitlines() if line.startswith('RAW_COMMAND\t')]
    assert [int(r[0]) for r in witnesses]==[0,2,3,6]
    write(HERE/'NATIVE_COMMANDS.json',dict(mod=sha(mod),retail=RETAIL,commands=witnesses,scope='Original CommunicationMod private command paths with preloaded seven-position original MonsterGroup, card queue reference, and actual fire-potion DamageAction target. Readiness methods stubbed.'))
    print(witnesses)
