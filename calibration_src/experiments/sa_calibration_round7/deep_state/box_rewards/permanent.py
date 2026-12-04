"""Display Parasite in the permanent deck as soon as Writhing Mass has implanted it."""
from dataclasses import replace
from . import session

def observer(engine):
    before=None
    def project(frame):
        nonlocal before
        v=frame.state.vector
        if (frame.done or v[4:9]!=(3,20,9,1,5) or v[993]!=session.MASS or any(v[1045:1253])
                or session.SPECIAL.intersection(dict(session.base.game.relics(v)))):
            before=None
            return frame
        core=engine._source._env;raw=engine._source._current
        if (raw.engine_steps!=frame.engine_steps or raw.raw_base[706:898]!=v[706:898]
                or v[1761]!=2 or v[1763]!=v[22] or not 0<v[22]<96):return frame
        deck=session.base.game.deck(v)
        if not session.implant().read(core,frame.engine_steps,int(v[3])):
            before=(int(v[3]),deck)
            return frame
        if before!=(int(v[3]),deck):return frame
        n=len(deck);pos=706+2*n
        if n!=int(v[22]) or any(v[pos:pos+2]) or v[2587+n]:return frame
        values=list(v);values[22]+=1;values[1763]+=1;values[pos]=session.PARASITE
        return replace(frame,state=replace(frame.state,vector=tuple(values)))
    return project
