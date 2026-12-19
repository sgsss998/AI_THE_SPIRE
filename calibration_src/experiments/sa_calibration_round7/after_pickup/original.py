"""Reopen the original game and hash the precise reward, event, and relic methods."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import read,write,sha
from .sources import HERE

def run():
    assert sha(JAR)==RETAIL
    rules={
        ('rooms.AbstractRoom','update()V'):('haveMonstersEscaped','addGoldToRewards','mugged','openCombat'),
        ('monsters.MonsterGroup','haveMonstersEscaped()Z'):('AbstractMonster.escaped','ICONST_0','ICONST_1'),
        ('monsters.exordium.Looter','die()V'):('stolenGold','addStolenGoldToRewards'),
        ('monsters.exordium.Looter','takeTurn()V'):('mugged','EscapeAction'),
        ('screens.CombatRewardScreen','openCombat(Ljava/lang/String;)V'):('ICONST_0','openCombat'),
        ('screens.CombatRewardScreen','setupItemReward()V'):('RewardItem.<init>()V','cards:','ArrayList.add'),
        ('relics.DarkstonePeriapt','onObtainCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V'):('CardColor.CURSE','IF_ACMPNE','increaseMaxHp'),
        ('rooms.AbstractRoom','endBattle()V'):('Meat on the Bone','AbstractRelic.onTrigger'),
        ('events.exordium.GoldenWing','buttonEffect(I)V'):('AbstractPlayer.damage','getPurgeableCards','GridCardSelectScreen.open'),
        ('events.exordium.GoldenWing','purgeLogic()V'):('CardGroup.removeCard',),
        ('events.shrines.Transmogrifier','buttonEffect(I)V'):('getPurgeableCards','GridCardSelectScreen.open'),
        ('events.shrines.Transmogrifier','update()V'):('CardGroup.removeCard','miscRng','transformCard'),
        ('relics.BottledTornado','update()V'):('inBottleTornado',),
    }
    defs=dump(tuple(dict.fromkeys([n for n,k in rules]+['relics.DreamCatcher','relics.MeatOnTheBone'])))
    out={}
    for (n,k),terms in rules.items():
        lines=defs[n][k];body='\n'.join(lines)
        assert all(x in body for x in terms),(n,k,terms)
        out[n+'#'+k]=dict(digest=sha256(body.encode()).hexdigest(),ops=[x for x in lines if any(t in x for t in terms)])
    assert 'onEquip()V' not in defs['relics.DreamCatcher']
    assert not any(k.startswith(('onLoseHp','onAttacked')) for k in defs['relics.MeatOnTheBone'])
    eggs=read(HERE.parent/'elite_claims/ORIGINAL.json')
    assert eggs['jar']==RETAIL and eggs['real_egg_preview_and_receipt']['MoltenEgg2']==['1,0,0','1,0,0']
    return dict(jar=RETAIL,original_methods=out,dream_catcher_no_pickup_effect=True,
                meat_on_the_bone_event_has_no_damage_hook=True,molten_egg_preview_and_receipt=eggs['real_egg_preview_and_receipt'])
if __name__=='__main__':write(HERE/'ORIGINAL.json',run())
