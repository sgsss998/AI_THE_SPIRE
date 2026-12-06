"""Use the retail Silent pool, rarity and RNG state to check exact potion and card outcomes."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from experiments.sa_calibration_round7.event_results.session import deck,TYPES
from experiments.sa_calibration_round7.event_results.shuffle import MASK,JAVA_MASK,MULT
from .. import session as base

HERE=Path(__file__).resolve().parent
POOL=json.loads((HERE/'ORIGINAL.json').read_text())['ordered']
BREW=base.POTIONS['ENTROPIC_BREW']+1
PAINT,PRISM,DREAM,MEDICAL=(base.relic_id(k) for k in ('WAR_PAINT','PRISMATIC_SHARD','DREAM_CATCHER','MEDICAL_KIT'))
@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'physical.cpp','_r7_store_origin')

class Sequence:
    def __init__(self,state):self.a,self.b,self.calls=state
    def draw(self):
        a,b=self.a,self.b
        a^=(a<<23)&MASK
        self.a,self.b=b,a^b^(a>>17)^(b>>26)
        return (self.b+b)&MASK
    def integer(self,bound):
        self.calls+=1
        while True:
            bits=self.draw()>>1
            if bits-bits%bound+bound-1<1<<63:return bits%bound
    def next(self):self.calls+=1;return self.draw()
    def state(self):return self.a,self.b,self.calls

def expected_brew(before, slot, initial):
    stream=Sequence(initial);belt=list(before[17:22]);belt[slot]=0;held=dict(base.relics(before))
    if base.SOZU not in held:
        for _ in range(int(before[16])):
            roll=stream.integer(100)
            rarity='COMMON' if roll<65 else 'UNCOMMON' if roll<90 else 'RARE'
            while True:
                p=POOL[stream.integer(len(POOL))]
                if p['rarity']==rarity:break
            for j in range(int(before[16])):
                if belt[j]==0:
                    belt[j]=p['wire'];break
    hp=min(before[1],before[0]+5) if base.TOY in held else before[0]
    return tuple(belt),hp,stream.state()

def paint(before,state):
    s=Sequence(state);rand=(s.next()^MULT)&JAVA_MASK
    cards=list(deck(before))
    slots=[j for j,(c,up) in enumerate(cards) if up==0 and TYPES[str(int(c)-1)]=='SKILL']
    for count in range(len(slots),1,-1):
        while True:
            rand=(rand*MULT+11)&JAVA_MASK;bits=rand>>17
            if not count&(count-1):pick=(count*bits)>>31;break
            pick=bits%count
            if bits-pick+count-1<1<<31:break
        slots[count-1],slots[pick]=slots[pick],slots[count-1]
    for j in slots[:2]:cards[j]=(cards[j][0],1)
    return tuple(cards),s.state()

def extra_buy(before,after,slot,initial,final):
    rid=int(base.row_at(before,slot)[1])
    if rid not in (PRISM,PAINT,DREAM,MEDICAL):return False
    old=base.stock(before)
    cards,misc=paint(before,initial) if rid==PAINT else (deck(before),initial)
    return (after[:2]==before[:2] and after[2]==before[2]-old[slot][3] and after[3:23]==before[3:23]
        and base.relics(after)==base.relics(before)+((rid,0),)
        and base.stock(after)==old[:slot]+((0,)*5,)+old[slot+1:] and deck(after)==cards and final==misc)

def check_brew(before,after,slot,initial,final):
    belt,hp,expected=expected_brew(before,slot,initial)
    return (after[0]==hp and after[1:17]==before[1:17] and after[17:22]==belt and before[22:26]==after[22:26]
        and base.relics(before)==base.relics(after) and deck(before)==deck(after) and base.stock(before)==base.stock(after)
        and expected==final)
