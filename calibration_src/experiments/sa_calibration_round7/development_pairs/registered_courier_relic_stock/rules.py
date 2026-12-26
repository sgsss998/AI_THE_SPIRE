"""Predict the merchant's tier, relic-pool tail and sequentially rounded sale price."""
from ..registered_shop_frontiers.prediction import f32
from ...shop_range.followup.effects import Sequence

EXCLUDED={'Old Coin','Smiling Mask','MawBank','The Courier'}
PRICE={'common':150,'uncommon':250,'rare':300}
KEPT=('common','uncommon','rare','shop')

def draw(pools,before,member,excluded=EXCLUDED):
    stock={k:list(pools[k]) for k in KEPT}
    rng=Sequence(tuple(map(int,before)))
    skipped=[]
    while True:
        roll=rng.integer(100)
        tier='common' if roll<48 else 'uncommon' if roll<82 else 'rare'
        if not stock[tier]:return None
        relic=stock[tier].pop()
        if relic not in excluded:break
        skipped.append(relic)
    unit=f32((rng.next()>>40)/(1<<24))
    scale=f32(f32(.95)+f32(unit*f32(f32(1.05)-f32(.95))))
    price=int(f32(f32(PRICE[tier]*scale)+.5))
    price=int(f32(f32(price*f32(.8))+.5))
    if member:price=int(f32(f32(price*f32(.5))+.5))
    return dict(name=relic,tier=tier,price=price,merchant=rng.state(),pools=stock,skipped=skipped)

def calls(start,end,limit=4096):
    rng=Sequence((*map(int,start),0))
    sought=tuple(map(int,end))
    for count in range(limit+1):
        if rng.state()[:2]==sought:return count
        rng.next()
    return None

def presentation(words,audible,pear):
    rng=Sequence((*map(int,words),0))
    if audible:rng.next()
    if pear:
        rng.integer(3)
        for _ in range(3+18*7):rng.next()
    rng.integer(3)
    rng.integer(5)
    for _ in range(4):rng.next()  # two speech choices followed by two FloatyEffect draws
    return rng.state()
