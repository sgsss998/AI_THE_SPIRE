"""Pin elite reward order and the original Whetstone shuffle without starting a client."""
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import write,sha
from .verify import HERE

def evidence():
    names=('rooms.AbstractRoom','rooms.MonsterRoomElite','screens.CombatRewardScreen','relics.Whetstone','relics.Pantograph','relics.SmilingMask','relics.AncientTeaSet','relics.RegalPillow')
    assert sha(JAR)==RETAIL
    d=dump(names);room=d[names[0]]['update()V'];elite=d[names[1]]['dropReward()V']
    order=[l for l in room if any(t in l for t in ('addGoldToRewards','AbstractRoom.dropReward()','addPotionToRewards'))]
    assert all('addGoldToRewards' in q for q in order[:-2]) and 'dropReward()' in order[-2] and 'addPotionToRewards' in order[-1]
    assert any('addRelicToRewards' in l for l in elite)
    cards=d[names[2]]['setupItemReward()V'];copy=next(i for i,l in enumerate(cards) if 'AbstractRoom.rewards:' in l)
    extra=next(i for i,l in enumerate(cards) if 'rewards.RewardItem.<init>()' in l)
    assert copy<extra and any('MonsterRoomElite' in l for l in cards[copy:extra])
    whet=d[names[3]]['onEquip()V']
    terms=('canUpgrade','CardType.ATTACK','AbstractDungeon.miscRng','randomLong','Collections.shuffle','AbstractCard.upgrade')
    assert all(any(term in l for l in whet) for term in terms)
    passive={k:list(d[k]) for k in names[4:]}
    assert all('onEquip()V' not in ks for ks in passive.values())
    return dict(jar=RETAIL,elite_order=order,elite_relic_creation=[r for r in elite if 'addRelicToRewards' in r],
                choose_card_after_room_drops=[cards[copy],cards[extra]],
                whetstone_indexed_shuffle=[l for l in whet if any(t in l for t in terms)],passive_pickup_methods=passive)

if __name__=='__main__':write(HERE/'ORIGINAL.json',evidence())
