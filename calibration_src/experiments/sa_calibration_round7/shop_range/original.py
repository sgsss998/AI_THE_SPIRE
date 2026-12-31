"""Verify the retail bridge menu and physical acquisition rules, plus two live shop visits."""
import json
from hashlib import sha256
from experiments.neow_talk_mask193.verify import BASE, CM, bytecode
from experiments.ordinary_reward_hooks193.audit import JAR, RETAIL, dump
from experiments.reward_mask_parity193.verify import retail
from experiments.public_shop.verify import CONTROL,load_native
from experiments.sa_calibration_round5.replay import original_inputs
from experiments.sa_calibration_round6.reference import sha,write
from .audit import HERE

def run():
    assert sha(JAR)==RETAIL and sha(BASE/'mods/CommunicationMod.jar')==CM
    subs=bytecode(BASE/'mods/CommunicationMod.jar',['communicationmod.ChoiceScreenUtils','communicationmod.CommandExecutor'])
    methods={m.split('(')[0]:m for m in subs.split('METHOD ')[1:]}
    active=methods['getAvailableShopItems']; words=('purge','getShopScreenCards','getShopScreenRelics','getShopScreenPotions')
    assert [active.index(word) for word in words]==sorted(active.index(word) for word in words)
    assert 'gold:I' in active and all(word in methods['makeShopScreenChoice'] for word in ('getPurgeableCards','ShopScreenPatch.hoverCard','StoreRelic.relic','StorePotion.potion','Hitbox.clicked'))
    names=('shop.StorePotion','shop.StoreRelic','relics.Abacus','relics.PotionBelt','relics.InkBottle','relics.HappyFlower','relics.Sundial','relics.Waffle','potions.FruitJuice','potions.BloodPotion','relics.ToyOrnithopter')
    defs=dump(names);post=defs[names[0]]['purchasePotion()V']
    i=next(i for i,l in enumerate(post) if 'Sozu' in l)
    assert next(i for i,l in enumerate(post) if 'RETURN' in l)>i and next(i for i,l in enumerate(post) if 'obtainPotion' in l)>i+6
    buy=defs[names[1]]['purchaseRelic()V']
    assert next(i for i,l in enumerate(buy) if 'loseGold' in l)<next(i for i,l in enumerate(buy) if 'instantObtain' in l)
    def has(cls,method,term):return any(term in l for l in defs[cls][method])
    assert 'onEquip()V' not in defs[names[2]] and 'onEquip()V' not in defs[names[4]]
    assert has(names[4],'<init>()V','.counter:I') and all(has(n,'onEquip()V','.counter:I') for n in names[5:7])
    assert sum('PotionSlot.<init>' in l for l in defs[names[3]]['onEquip()V'])==2
    assert all(has(names[7],'onEquip()V',term) for term in ('BIPUSH 7','increaseMaxHp','heal(I)'))
    assert has(names[8],'getPotency(I)I','ICONST_5') and has(names[9],'getPotency(I)I','BIPUSH 20')
    pots=retail()
    games,_=load_native()
    examples=[]
    for i in (19,20,21,24,25):
        raw=json.loads((CONTROL/'observations'/f'{i:04}'/'bridge_snapshot.json').read_text())
        examples.append(dict(source='live_positive_wallet',raw=raw['raw_hash'],screen=games[i]['screen_type'],
                     listed=games[i].get('choice_list'),wallet=games[i]['gold'],potions=games[i]['potions']))
    log=original_inputs()
    for i in (244,245,247):
        r=log[i];g=r['before']['raw']['game_state']
        examples.append(dict(source='live_natural',raw=r['before']['raw_hash'],screen=g['screen_type'],
                             legal=r['legal'],listed=g.get('choice_list'),wallet=g['gold'],potions=g['potions']))
    sig=lambda t:sha256(t.encode()).hexdigest()
    return dict(original=RETAIL,bridge=CM,potions=pots,live_shop_pages=examples,
                ordinary_passive_proof=sha(HERE.parent/'event_results/PASSIVE.json'),
                shop_menu={k:sig(methods[k]) for k in ('getShopRoomChoices','getAvailableShopItems','getShopScreenChoices','makeShopScreenChoice')},
                relic_and_potion_methods={cls:{n:sig('\n'.join(ls)) for n,ls in body.items() if n.startswith(('<init>','use(','onEquip(','getPotency(','onUsePotion','purchase'))} for cls,body in defs.items()})
if __name__=='__main__':write(HERE/'ORIGINAL.json',run())
