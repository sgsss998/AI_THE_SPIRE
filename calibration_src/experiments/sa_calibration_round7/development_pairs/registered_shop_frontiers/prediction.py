"""Predict a Courier colorless replacement from the three pre-purchase random streams."""
import json
from pathlib import Path
from ...late_shops.courier.prediction.predict import f32
from ...shop_range.followup.effects import Sequence

HERE = Path(__file__).resolve().parent
POOL = json.loads((HERE/'POOL.json').read_text())
OPTIONS = {rarity: [name for name, category in POOL if category == rarity] for rarity in ('UNCOMMON', 'RARE')}


def unit(stream):
    return f32((stream.next() >> 40) / (1 << 24))


def replacement(card_state, merchant_state, member=False):
    card = Sequence(tuple(map(int, card_state)))
    merchant = Sequence(tuple(map(int, merchant_state)))
    rarity = 'RARE' if unit(merchant) < f32(.3) else 'UNCOMMON'
    choices = OPTIONS[rarity]
    name = choices[card.integer(len(choices))]
    scale = f32(f32(.9) + f32(unit(merchant) * f32(f32(1.1) - f32(.9))))
    price = f32(f32(f32(scale * (150 if rarity == 'RARE' else 75)) * f32(1.2)) * f32(.8))
    return dict(name=name, rarity=rarity, price=int(f32(price*.5) if member else price),
                card=card.state(), merchant=merchant.state())


def presentation(words, audible):
    stream = Sequence((*map(int, words), 0))
    if audible:
        stream.next()       # Shop purchase sound pitch.
    stream.next()           # Speech timer.
    stream.integer(3)       # Merchant voice line.
    stream.integer(5)       # Text line.
    stream.next()           # Bubble facing.
    stream.next()           # Bubble height.
    return stream.state()
