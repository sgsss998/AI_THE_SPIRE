"""Retain the public on-acquire effect of a Silent A20 free common relic at the opening."""
from silent_env.observation import schema

# Values are original displayed counters plus one (zero represents no counter).
PLAIN = ('THE_BOOT','BLOOD_VIAL','MEAL_TICKET','AKABEKO','LANTERN','REGAL_PILLOW','BAG_OF_PREPARATION',
         'ANCIENT_TEA_SET','SMILING_MASK','PRESERVED_INSECT','MAW_BANK','ART_OF_WAR','TOY_ORNITHOPTER',
         'CERAMIC_FISH','VAJRA','CENTENNIAL_PUZZLE','ODDLY_SMOOTH_STONE','BRONZE_SCALES','JUZU_BRACELET',
         'DREAM_CATCHER','ORICHALCUM','ANCHOR','BAG_OF_MARBLES','SNECKO_SKULL')
INITIAL_COUNTERS = dict.fromkeys(PLAIN,0)
INITIAL_COUNTERS.update(dict(PEN_NIB=1,NUNCHAKU=1,OMAMORI=3,HAPPY_FLOWER=1,TINY_CHEST=1,WHETSTONE=0))
RELICS=schema()['enums']['RelicId']
CARDS=schema()['enums']['CardId']
def relic_id(name):
    return RELICS[name]+1
def card_id(name):
    return CARDS[name]+1
COUNTERS={relic_id(k):v for k,v in INITIAL_COUNTERS.items()}
START=(card_id('ASCENDERS_BANE'),)+(card_id('STRIKE_GREEN'),)*5+(card_id('DEFEND_GREEN'),)*5+(card_id('SURVIVOR'),card_id('NEUTRALIZE'))
ATTACK={card_id('STRIKE_GREEN'),card_id('NEUTRALIZE')}
OFFER=(9,8,2,0,0,1)
