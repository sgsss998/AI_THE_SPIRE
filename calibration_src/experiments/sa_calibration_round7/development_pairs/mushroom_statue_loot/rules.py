"""Check the original game's event and manual-use rules independently of the Python bindings."""
from experiments.ordinary_reward_hooks193.audit import dump
from . import source

def run():
    required={'events.exordium.Mushrooms':'buttonEffect(I)V','rooms.AbstractRoom':'addPotionToRewards()V',
              'potions.FairyPotion':'canUse()Z'}
    methods=dump(tuple(required))
    bodies={kind:methods[kind][method] for kind,method in required.items()}
    buttons=bodies['events.exordium.Mushrooms']
    assert all(any(word in line for line in buttons) for word in ('BIPUSH 20','BIPUSH 30','addGoldToRewards','LDC Odd Mushroom','addRelicToRewards','enterCombat()V'))
    potion=bodies['rooms.AbstractRoom']
    assert all(any(word in line for line in potion) for word in ('White Beast Statue','potionRng','returnRandomPotion','blizzardPotionMod'))
    assert bodies['potions.FairyPotion']==['0: ICONST_0','1: IRETURN']
    source.campaign.write(source.HERE/'RULES.json',dict(original=source.RETAIL,methods=required,bytecode=bodies))
if __name__=='__main__':run()
