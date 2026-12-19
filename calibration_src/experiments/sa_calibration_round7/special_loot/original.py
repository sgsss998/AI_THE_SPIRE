"""Check the original installed game and bridge implementations without bringing up a game window."""
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.neow_talk_mask193.verify import BASE,CM,bytecode
from experiments.sa_calibration_round6.reference import sha,write
from .verify import HERE


def evidence():
    game=dump(('screens.CombatRewardScreen','screens.CardRewardScreen','ui.buttons.SingingBowlButton','relics.ToxicEgg2','potions.SmokeBomb','rooms.AbstractRoom'))
    cm=BASE/'mods/CommunicationMod.jar';assert sha(JAR)==RETAIL and sha(cm)==CM
    data=bytecode(cm,['communicationmod.ChoiceScreenUtils'])
    proof={}
    def source(label,cl,m,need):
        body=next(v for k,v in game[cl].items() if k.startswith(m))
        for key in need:assert any(key in q for q in body),(cl,m,key)
        proof[label]=dict(java_class=cl,method=m,excerpt=[q for q in body if any(key in q for key in need)])
        return body
    source('wheel_second_card_reward','screens.CombatRewardScreen','setupItemReward(',['Prayer Wheel','rewards.RewardItem.<init>()','java.util.ArrayList.add'])
    source('card_page_bowl_relic_and_control','screens.CardRewardScreen','open(Ljava/util/ArrayList;Lcom/megacrit/cardcrawl/rewards/RewardItem;Ljava/lang/String;)', ['LDC Singing Bowl','SingingBowlButton.show'])
    bowl=source('only_this_bundle_is_removed','ui.buttons.SingingBowlButton','onClick(',['increaseMaxHp','SingingBowlButton.rItem','java.util.ArrayList.remove'])
    hp=next(i for i,line in enumerate(bowl) if 'increaseMaxHp' in line)
    assert 'ICONST_2' in bowl[hp-2]
    proof['only_this_bundle_is_removed']['gain_max_hp']=bowl[hp-2:hp+1]
    source('toxic_egg_only_upgrades_skills','relics.ToxicEgg2','onObtainCard(',['CardType.SKILL','canUpgrade','AbstractCard.upgrade'])
    source('marked_as_smoke','potions.SmokeBomb','use(',['RoomPhase.COMBAT','AbstractRoom.smoked'])
    room=source('smoke_opens_reward_screen','rooms.AbstractRoom','update(',['AbstractRoom.smoked','CombatRewardScreen.openCombat(Ljava/lang/String;Z)'])
    source('empty_smoke_reward_proceed','screens.CombatRewardScreen','openCombat(Ljava/lang/String;Z)',['CombatRewardScreen.smoke','ProceedButton.show','IFNE ->157','setupItemReward()'])
    for method,markers in [('getCardRewardScreenChoices',['isBowlAvailable','LDC_W bowl','ArrayList.add']),('makeCardRewardChoice',['SingingBowlButton.onClick','closeFromBowlButton','Hitbox.clicked'])]:
        body=next(text.splitlines() for text in data.split('\nMETHOD ') if text.startswith(method+'('))
        assert all(any(key in line for line in body) for key in markers)
        proof[method]=[line for line in body if any(key in line for key in markers)]
    return dict(game_sha256=RETAIL,bridge_sha256=CM,verified=proof)


if __name__=='__main__':write(HERE/'ORIGINAL_RULES.json',evidence())
