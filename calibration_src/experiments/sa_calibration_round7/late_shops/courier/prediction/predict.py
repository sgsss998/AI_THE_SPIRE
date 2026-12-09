"""Use only the pre-purchase snapshot captured from original objects and RNGs."""
from struct import pack,unpack
from ....shop_range.followup.effects import Sequence

def f32(n):return unpack('f',pack('f',n))[0]

def price(stream,base):
    fraction=f32((stream.next()>>40)/(1<<24))
    scale=f32(f32(0.9)+f32(fraction*f32(f32(1.1)-f32(0.9))))
    return int(f32(f32(scale*base)*f32(0.8)))

def predict(source):
    if (source['global_class']!='com.badlogic.gdx.math.RandomXS128' or source['room']!='com.megacrit.cardcrawl.rooms.ShopRoom' or
        source['relics']!=['The Courier'] or source['ascension']!=20 or source['bought'][2]!='GREEN'):
        raise ValueError('Uncovered shop conditions')
    card=Sequence(tuple(map(int,source['game_card_rng'])))
    merchant=Sequence(tuple(map(int,source['merchant_rng'])))
    global_random=Sequence((*map(int,source['global_rng']),0))
    val=card.integer(100)+source['bias'];kind=source['bought'][1]
    rarity='RARE' if val<source['base_rare'] else 'COMMON' if val>=source['base_rare']+source['base_uncommon'] else 'UNCOMMON'
    fallbacks={'RARE':('RARE','UNCOMMON','COMMON'),'UNCOMMON':('UNCOMMON','COMMON'),'COMMON':('COMMON','UNCOMMON')}
    options=[]
    for candidate in fallbacks[rarity]:
        options=[face for face in source['pool'][candidate] if face[1]==kind]
        if options:break
    if not options:raise ValueError('No purchasable typed card in original pool')
    options.sort(key=lambda face:face[0].encode("utf-16-be"))
    selected=options[global_random.integer(len(options))]
    if selected[2]!='GREEN':raise ValueError('Unexpected colorless reroll')
    quoted=price(merchant,{'COMMON':50,'UNCOMMON':75,'RARE':150}[candidate])
    return dict(item=selected[0],price=quoted,gold=source['gold']-source['bought'][3],game=list(card.state()),merchant=list(merchant.state()))
