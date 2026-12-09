"""Pin original action queue, HP loss, death clearing, Horn, shuffle and reward generation."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from . import source
METHOD={
'powers.ChokePower':('onUseCard',),'actions.common.LoseHPAction':('update',),'core.AbstractCreature':('decrementBlock',),
'monsters.AbstractMonster':('damage','updateDeathAnimation','die'),'cards.tempCards.Shiv':('use',),'cards.green.Strike_Green':('use',),'cards.green.Defend_Green':('use',),
'cards.green.Predator':('use',),'cards.green.Neutralize':('use',),'relics.GremlinHorn':('onMonsterDeath',),
'actions.common.DrawCardAction':('update',),'cards.CardGroup':('shuffle',),'rooms.AbstractRoom':('update',)}
def run():
    c=source.campaign;assert c.sha(JAR)==RETAIL;out={}
    for cl,defs in dump(tuple(METHOD)).items():
        entries={}
        for k,ops in defs.items():
            if k.split('(')[0] not in METHOD[cl]:continue
            refs=[op for op in ops if any(t in op for t in ('LoseHPAction','HP_LOSS','loseBlock','currentHealth','ArrayList.clear','GainEnergyAction.<init>','DrawCardAction.<init>','addToBot','DamageAction.<init>','GainBlockAction.<init>','EmptyDeckShuffleAction','Collections.shuffle','treasureRng','getRewardCards','dropReward','blizzardPotionMod'))]
            entries[k]=dict(hash=sha256('\n'.join(ops).encode()).hexdigest(),references=refs)
        assert set(x.split('(')[0] for x in entries)==set(METHOD[cl]),cl
        out[cl]=entries
    c.write(source.HERE/'ORIGINAL_RULES.json',dict(retail=RETAIL,methods=out))
if __name__=='__main__':run()
