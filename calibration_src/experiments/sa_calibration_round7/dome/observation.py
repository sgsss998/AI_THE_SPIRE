"""Join live pending moves to the existing five policy-visible monster slots."""
from .session import DOME, reader


def pending(engine, frame):
    v = frame.state.vector
    if frame.done or v[6:8] != (9,1) or DOME not in v[32:112:2]:
        return (0,)*5
    live = [i for i in range(5) if v[994+52*i]>0 and not v[997+52*i] and not v[998+52*i]]
    moves = [r for r in reader().read(engine._source._env,frame.engine_steps) if r[0]]
    values = [0]*5
    # The combat bridge can retain a vanished parent. Match living rows in physical order.
    if len(moves)!=len(live) or any(list(v[993+52*i:996+52*i])!=r[:3] for i,r in zip(live,moves)):
        for i in live:
            values[i] = -1
        return tuple(values)
    for i, (_,_,_,move) in zip(live,moves):
        values[i] = move if move>0 else -1
    return tuple(values)
