"""Recover every physical tile when original acquire hooks and the current belt are neutral on a match."""
from ..registered_library_effects import session as library
from ..matching_inventory import session as old

PASSIVE=library.NEUTRAL-{old.matching.relic_id('OMAMORI')}
def eligible(v):
    count=int(v[23]);slots=int(v[16]);held=set(v[32:32+2*count:2])
    return (0<count<40 and len(held)==count and held<=PASSIVE and 1<=slots<=5 and not any(v[17+slots:22])
            and set(v[17:17+slots])<=library.DISCARD_ONLY|{0} and 0<v[22]<96)

def install(e):
    if getattr(e,'_r7_neutral_matching',False):return e
    previous=e._start_match
    old.bind(old.matching.install,RELICS=PASSIVE)(e)
    expanded=e._start_match
    def start(before,frame):
        v=frame.state.vector
        if (before is None or before.state.vector[6]!=5 or frame.page!='DELEGATED' or v[5:10]!=(20,1,0,3,old.board.EVENT)
                or not eligible(v) or not old.preview(v,old.faces(e,frame))):
            return previous(before,frame)
        result=expanded(before,frame)
        match=getattr(e,'_match_game',None)
        if match is not None and result.page==old.board.INTRO:match.checked_inventory=True
        return result
    e._start_match=start;e._r7_neutral_matching=True
    return e
