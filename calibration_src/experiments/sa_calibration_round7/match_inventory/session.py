"""Open the physically observed matching table with relics that leave event card acquisition unchanged."""
from experiments.common_relic193.rules import relic_id
from ..combat_edges.campaign_stops import match_potions as pot

RELICS={relic_id(key) for key in ("CALLING_BELL","INCENSE_BURNER","REGAL_PILLOW","MEAT_ON_THE_BONE",
    "BUSTED_CROWN","DEAD_BRANCH","TOUGH_BANDAGES","BIRD_FACED_URN","RING_OF_THE_SNAKE")}
board=pot.original


def install(engine):
    old_start=engine._start_match
    def start(before,frame):
        result=old_start(before,frame)
        if (result is not frame or before is None or getattr(engine,"_match_game",None) is not None or frame.done or frame.page!="DELEGATED"
                or before.state.vector[6]!=5):return result
        raw=engine._raw;v=frame.state.vector
        held={int(z) for z in v[32:112:2] if z}
        if (v[5:10]!=(20,1,0,3,board.EVENT) or not held or not held<=RELICS or raw is not engine._source._current
                or raw.state.vector!=v or len(board.deck(v))!=v[22] or not 0<v[22]<96):return result
        belt=set(pot.drinks(raw))|set(pot.checked.drops(raw))
        if {i for i,on in enumerate(frame.supported_actions) if on}!=belt:return result
        first=board.read_board(raw,5)
        if first.first is not None or any(first.card_ids) or first.selectable!=tuple(range(12)):return result
        engine._match_game=board.Match(raw,frame,board.INTRO,5,tuple(v[6:10]))
        return engine._match_frame()
    engine._start_match=start
    return engine
