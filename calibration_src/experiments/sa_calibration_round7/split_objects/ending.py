"""Carry witnessed Slime Boss parent identities into the player's death snapshot."""
from dataclasses import replace
from .. import bonfire_offerings
from ..dome import descendants as layout
from . import session as slime

def terminal_rows(previous, frame, mark, witness):
    if previous is None or mark is None or not frame.done or previous.done:
        return None
    a, b = previous.state.vector, frame.state.vector
    if (a[0] <= 0 or b[0] != 0 or a[3:10] != b[3:10] or b[4:9] != (1,20,9,1,7)
            or layout.DOME in b[32:112:2] or mark.floor != a[3] or mark.side not in (0,1)
            or previous.engine_steps + 1 != frame.engine_steps or a[1770] != 5 or b[1770] != 4
            or any(frame.supported_actions) or witness['steps'] != frame.engine_steps
            or not witness['in_battle'] or witness['undecided']):
        return None
    order = layout.ORDERS[mark.side]
    if tuple(witness['physical_order']) != order or len(witness['rows']) != 4:
        return None
    old = slime.boss.ROWS(a)
    raw = slime.boss.ROWS(b)
    ghosts = (mark.parent,mark.boss) if mark.side == 0 else (mark.boss,mark.parent)
    if tuple(row for row,j in zip(old,order) if j < 0) != ghosts or any(raw[4]):
        return None
    for actor, row in zip(witness['rows'],raw):
        name = 'INVALID' if actor['id'] == 'INVALID = 0' else actor['id']
        if (slime.ordinary.MONSTERS.get(name,-2) + 1 != row[0]
                or (actor['hp'],actor['max'],actor['block'],actor['targetable']) != (*row[1:4],bool(row[6]))):
            return None
    for k,j in enumerate(order):
        if j >= 0 and (old[k][0],old[k][2]) != (raw[j][0],raw[j][2]):
            return None
    return tuple(raw[j] if j >= 0 else old[k] for k,j in enumerate(order))

class Session(bonfire_offerings.Session):
    def project(self,frame):
        before = getattr(self,'_terminal_prior',None)
        mark = getattr(self,'_terminal_family',None)
        self._terminal_prior = frame
        self._terminal_family = getattr(self.engine,'_r7_following_split',None)
        if frame.done and before is not None and mark is not None:
            raw = self.engine._raw
            if raw is self.engine._source._current and raw.engine_steps == frame.engine_steps:
                witness = slime.ordinary.r3.ordinary.observer().inspect(self.engine._source._env)
                rows = terminal_rows(before,frame,mark,witness)
                if rows:
                    v = list(frame.state.vector)
                    v[993:1253] = [x for actor in rows for x in actor]
                    v[1770] = len(rows)
                    frame = replace(frame,state=replace(frame.state,vector=tuple(v)))
        return frame
