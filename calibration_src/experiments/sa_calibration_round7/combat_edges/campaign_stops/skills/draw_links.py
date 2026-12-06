"""Link each Secret Technique menu position to its sorted, full-semantics draw-pile row."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from . import session


def values(v, draw, grid):
    if len(draw) > 64 or len(set(grid)) != len(grid) or any(not 0 <= i < len(draw) for i in grid):
        raise InterfaceMismatch('Invalid displayed draw-pile references')
    # For equal cards, break ties by their public display order. Swapping native
    # indices that describe identical cards must leave the public vector unchanged.
    rank={physical:j for j,physical in enumerate(grid)}
    def key(i):
        cid,_,upgrade,cost,turn,free,misc=draw[i]
        return (cid,upgrade,cost,turn,misc,free)
    order=sorted(range(len(draw)),key=lambda i:(key(i),rank.get(i,len(grid))))
    dynamic=[];refs={physical:11+j for j,physical in enumerate(order)}
    for j,i in enumerate(order):
        cid,up,cost,turn,misc,free=key(i)
        if (v[1313+2*j:1315+2*j]!=(cid,up) or not -128<=cost<=127 or not -128<=turn<=127
                or not -32768<=misc<=32767 or free not in (0,1)):
            raise InterfaceMismatch('Draw-pile dynamics disagree with the published identities')
        dynamic.extend((cost,turn,misc,free))
    if any(v[1313+2*len(draw):1441]):
        raise InterfaceMismatch('Missing physical cards in the draw-pile projection')
    ds=(2,*dynamic,*([0]*(256-len(dynamic))))
    links=(2,*(refs[i] for i in grid),*([0]*(64-len(grid))))
    if ((v[1815] and tuple(v[1815:2072])!=ds) or (v[2683] and tuple(v[2683:2748])!=links)):
        raise InterfaceMismatch('Previously observed draw data conflicts with the physical selection')
    return ds,links


def project(engine,frame):
    if frame.page!=session.GRID:return frame
    raw,cards,grid=engine._r7_skill_grid
    if raw is not engine._source._current or raw.engine_steps!=frame.engine_steps or session.previous.cards(engine)!=cards:
        raise InterfaceMismatch('Stale Secret Technique draw-pile source')
    v=frame.state.vector
    ds,links=values(v,cards[2],grid)
    out=list(v);out[1815:2072]=ds;out[2683:2748]=links
    return replace(frame,state=replace(frame.state,vector=tuple(out)))
