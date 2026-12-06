"""Open the tested event boards with an empty belt or the observed combat-only potions."""
from ...shop_range.audit import POT
from ...match_inventory import session as matching
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind

PARTIES=(
    ('RING_OF_THE_SNAKE','SHURIKEN'),('RUNIC_PYRAMID',),('HOVERING_KITE',),('SLAVERS_COLLAR',),('SACRED_BARK',),
    ('SLAVERS_COLLAR','BAG_OF_MARBLES','ORNAMENTAL_FAN','COFFEE_DRIPPER','PRESERVED_INSECT'))
ALLOWED={frozenset(matching.relic_id(n) for n in row) for row in PARTIES}
COMBAT_ONLY={'EXPLOSIVE_POTION','WEAK_POTION','LIQUID_MEMORIES','SKILL_POTION','GAMBLERS_BREW'}

def install(engine):
    original=engine._start_match
    expanded=bind(matching.install,RELICS=frozenset().union(*ALLOWED))
    expanded(engine)
    checked=engine._start_match
    def start(before,frame):
        v=frame.state.vector
        if (v[6:10]==(1,0,3,matching.board.EVENT) and
                {POT.get(i) for i in v[17:22] if i}<=COMBAT_ONLY and
                frozenset(i for i in v[32:112:2] if i) in ALLOWED):
            return checked(before,frame)
        return original(before,frame)
    engine._start_match=start
    return engine
