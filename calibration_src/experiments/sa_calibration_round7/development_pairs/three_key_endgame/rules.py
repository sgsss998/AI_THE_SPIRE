"""Store the exact original methods required by the F50 actions and timed display."""
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from .source import HERE,campaign
import hashlib
def run():
    required={
      'powers.WraithFormPower':('atEndOfTurn(',),
      'powers.RetainCardPower':('atEndOfTurn(',),
      'cards.green.WraithForm':('use(',),
      'cards.green.Nightmare':('use(',),
      'cards.green.Survivor':('use(',),
      'cards.green.SneakyStrike':('use(',),
      'potions.DexterityPotion':('use(',),'potions.FairyPotion':('canUse(',),
      'monsters.AbstractMonster':('updateDeathAnimation(',),
      'monsters.exordium.Cultist':('getMove(',),
      'monsters.beyond.AwakenedOne':('getMove(',),
    }
    extracted=dump(tuple(required));lookup={}
    for name,prefix in required.items():
        methods=extracted.get(name,{})
        hits={key:dict(sha256=hashlib.sha256(('\n'.join(body)+'\n').encode()).hexdigest(),effects=[line.strip() for line in body if any(t in line for t in ('newPhase','setMove','Nightmare','NightTerror','gainBlock','DiscardAction','Retain','DexterityPower','powers:','clear()','energy','Energy','ICONST_M1'))][:13]) for key,body in methods.items() if key.startswith(prefix)}
        if not hits:raise ValueError(name)
        lookup[name]=hits
    campaign.write(HERE/'ORIGINAL_RULES.json',dict(original=RETAIL,classes=lookup))
if __name__=='__main__':run()
