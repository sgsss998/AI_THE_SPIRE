"""Publish the matching board when the held relics have no hooks on receiving a matched card."""
from experiments.common_relic193.rules import relic_id
from ...match_board import session as checked

ADDITIONS=frozenset(relic_id(name) for name in (
    "ASTROLABE","NEOWS_LAMENT","GOLDEN_IDOL","VELVET_CHOKER","RUNIC_DOME","CURSED_KEY",
    "PHILOSOPHERS_STONE","SNECKO_EYE","CENTENNIAL_PUZZLE","ANCHOR","WHETSTONE","SOZU","BUSTED_CROWN",
))
RELICS=checked.original.RELICS | checked.EXTRA_RELICS | ADDITIONS


class MatchingMixin:
    def _start_match(self, previous, frame):
        base=super()._start_match(previous,frame)
        if base is not frame or previous is None or frame.done or frame.page!="DELEGATED":return base
        v=frame.state.vector
        raw=self._raw
        if (previous.state.vector[6]!=5 or v[5:10]!=(20,1,0,3,checked.original.EVENT)
                or raw is not self._source._current or raw.state.vector!=v or not 0<v[22]<96
                or len(checked.original.deck(v))!=v[22]):return base
        held={int(x) for x in v[32:112:2] if x}
        if not held.intersection(ADDITIONS) or not held<=RELICS:return base
        if {i for i,on in enumerate(frame.supported_actions) if on}!=set(checked.drops(raw)):return base
        board=checked.original.read_board(raw,5)
        if board.first is not None or any(board.card_ids) or board.selectable!=tuple(range(12)):return base
        self._match_game=checked.original.Match(raw,frame,checked.original.INTRO,5,tuple(v[6:10]))
        return self._match_frame()
