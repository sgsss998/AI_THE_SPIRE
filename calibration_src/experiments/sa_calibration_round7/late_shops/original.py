from pathlib import Path
from zipfile import ZipFile
from experiments.common_relic193.pools import core_pools
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,read,write
from ..deep_state.gremlin_leader.original import execute
from ..event_results.passive import extract
from ..event_results.session import relic_id
from .survey import HERE

def permissions():
    assert sha(JAR)==RETAIL
    passive=extract()['passive']
    native,_=core_pools()
    with ZipFile(JAR) as orig:
        identities={Path(k).stem.lower():Path(k).stem for k in orig.namelist() if '/relics/' in k and k.endswith('.class') and '$' not in k}
    mapping={}
    for key,name in native.items():
        code={'SNECKO_SKULL':'SneckoSkull','RING_OF_THE_SNAKE':'SnakeRing'}.get(key,name.replace(' ',''))
        if code.lower() in identities:mapping[key]='relics.'+identities[code.lower()]
    contents=dump(tuple(sorted(set(mapping.values())))+('relics.AbstractRelic','shop.StoreRelic','characters.AbstractPlayer'))
    assert contents['relics.AbstractRelic']['onSpendGold()V']==['0: RETURN']
    assert contents['relics.AbstractRelic']['onPreviewObtainCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V']==['0: RETURN']
    buy=contents['shop.StoreRelic']['purchaseRelic()V']
    assert all(any(k in ln for ln in buy) for k in ('IF_ICMPLT','loseGold','instantObtain','onPreviewObtainCard','isPurchased','Membership Card','Smiling Mask','The Courier'))
    exceptional={'MEMBERSHIP_CARD','SMILING_MASK','THE_COURIER'}
    eligible={key:wire for key,wire in passive.items() if key not in exceptional and not any(k.startswith('onPreviewObtainCard(') for k in contents[mapping[key]])}
    pay_safe={key:relic_id(key) for key,cls in mapping.items() if key!='THE_COURIER' and not any(k.startswith(('onSpendGold(','onLoseGold(')) for k in contents[cls])}
    return dict(jar=RETAIL,eligible=eligible,ordinary_payment=pay_safe,special_shop_ids=sorted(exceptional),
                menu_receipts=sha(HERE.parent/'shop_range/ORIGINAL.json'),purchase_method=buy)
def measured():
    classes=('rooms.ShopRoom','shop.ShopScreen','shop.StoreRelic','relics.Vajra','relics.BagOfPreparation','relics.MealTicket','metrics.MetricData','helpers.TipTracker','unlock.UnlockTracker','helpers.RelicLibrary','audio.SoundMaster')
    out=execute(HERE/'RetailPurchases.java','RetailPurchases',classes)
    checks=[l.split('\t') for l in out.splitlines() if l.startswith('CHECK\t')]
    assert len(checks)==9
    write(HERE/'ORIGINAL_PURCHASES.json',dict(jar=RETAIL,entry_point='StoreRelic.purchaseRelic',rows=checks,
         scope='Headless exact purchase method. Suppressed static graphics setup, sound and merchant speech. Physical inventory object, metric id, settled gold and isPurchased tested.'))
if __name__=='__main__':
    import sys
    if 'run' in sys.argv:measured()
    else:write(HERE/'PERMISSIONS.json',permissions())
