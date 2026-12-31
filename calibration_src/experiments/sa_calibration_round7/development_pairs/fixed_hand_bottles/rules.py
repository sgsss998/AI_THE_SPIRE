"""Read the original methods used by the pending selection and bottle settlement."""
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL,JAR,sha
from .source import HERE,campaign

RULES={
 ('potions.GamblersBrew','use'):('CardGroup.isEmpty','GamblingChipAction.<init>','addToBot'),
 ('actions.unique.GamblingChipAction','update'):('HandCardSelectScreen.open','DrawCardAction.<init>','moveToDiscardPile'),
 ('potions.EntropicBrew','use'):('potionSlots','returnRandomPotion(Z)','ObtainPotionAction.<init>','addToBot'),
 ('actions.common.ObtainPotionAction','update'):('AbstractPlayer.obtainPotion',),
 ('potions.PoisonPotion','use'):('PoisonPower.<init>','ApplyPowerAction.<init>','addToBot'),
 ('potions.RegenPotion','use'):('RegenPower.<init>','ApplyPowerAction.<init>','addToBot'),
 ('cards.green.Survivor','use'):('DiscardAction.<init>',),
 ('cards.colorless.Purity','use'):('ExhaustAction.<init>',),
 ('cards.green.WellLaidPlans','use'):('RetainCardPower.<init>',),
 ('powers.RetainCardPower','atEndOfTurn'):('RetainCardsAction.<init>',),
 ('actions.unique.RetainCardsAction','update'):('HandCardSelectScreen.open','selectedCards','addToTop'),
 ('powers.RegenPower','atEndOfTurn'):('RegenAction.<init>','addToTop'),
 ('actions.unique.RegenAction','update'):('AbstractCreature.heal','AbstractPower.amount'),
 ('screens.select.HandCardSelectScreen','selectHoveredCard'):('removeCard','selectedCards'),
 ('monsters.AbstractMonster','applyPowers'):('DamageInfo.applyPowers',),
}
def run():
    assert sha(JAR.read_bytes())==RETAIL
    blocks=dump(tuple(c for c,m in RULES));proof={}
    for (c,m),tokens in RULES.items():
        body=next(v for k,v in blocks[c].items() if k.startswith(m+'('))
        matches={t:[line for line in body if t in line] for t in tokens}
        if not all(matches.values()):raise AssertionError((c,m,{k:v for k,v in matches.items() if not v}))
        proof[c+'.'+m]=matches
    campaign.write(HERE/'RULES.json',dict(retail=RETAIL,methods=proof))
if __name__=='__main__':run()
