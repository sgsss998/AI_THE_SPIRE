"""Pin retail rule slices for the five potions, skip visibility, upgrade eligibility and turn cost."""
from hashlib import sha256
import json
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from ...campaign import write
from .session import HERE,POTIONS

def run():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    prev=json.loads((HERE.parent/'queued_drinks/ORIGINAL.json').read_text());assert prev['source']==RETAIL
    spec={'actions.unique.DiscoveryAction':['update()V','generateCardChoices(','generateColorlessCardChoices('],
          'screens.CardRewardScreen':['customCombatOpen('],'actions.unique.ArmamentsAction':['update()V'],
          'cards.AbstractCard':['setCostForTurn(I)V','canUpgrade()Z']}
    material=dump(tuple(spec));methods={}
    for cls,ids in spec.items():
        for key,body in material[cls].items():
            if any(key.startswith(x) for x in ids):
                methods[cls+'.'+key]=dict(sha256=sha256('\n'.join(body).encode()).hexdigest(),bytecode=body)
    modal=next(x['bytecode'] for key,x in methods.items() if '.customCombatOpen(' in key)
    assert any('skippable:Z' in x for x in modal) and any('SkipCardButton.show()' in x for x in modal)
    write(HERE/'ORIGINAL.json',dict(jar_sha256=RETAIL,potions={k:prev['cases'][k] for k in sorted(POTIONS)},methods=methods,
      older_complete_native_power_route='../../power_potion/RESULT.json',timing_probe='RetailHandOffers.java'))
if __name__=='__main__':run()
