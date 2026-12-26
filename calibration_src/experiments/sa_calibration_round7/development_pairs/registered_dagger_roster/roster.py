"""Track every original object, including retired daggers beyond the kernel's bounded mirror."""
from dataclasses import dataclass, replace
from ..registered_three_shapes.position import read as position
from ...death_family import session as family

SUMMON_ORDER = (4, 1, 3, 0)
NATIVE_CAPACITY = 64

@dataclass(frozen=True)
class Body:
    identity: int
    slot: int
    maximum: int

@dataclass(frozen=True)
class Roster:
    bodies: tuple
    heads: tuple
    bounded: tuple
    serial: int
    turn: int
    boss_move: str

    def positions(self):
        indices={b.identity:i for i,b in enumerate(self.bodies)}
        return tuple(indices.get(i,-1) for i in self.heads)

    def spawn(self,slot,maximum):
        body=Body(self.serial,slot,maximum)
        place=next((i for i,b in enumerate(self.bodies) if b.slot>=slot),len(self.bodies))
        all_bodies=(*self.bodies[:place],body,*self.bodies[place:])
        heads=list(self.heads);heads[slot]=body.identity
        bounded=list(self.bounded)
        if len(bounded)==NATIVE_CAPACITY:
            retired=next(i for i,b in enumerate(bounded) if heads[b.slot]!=b.identity)
            bounded.pop(retired)
        place=next((i for i,b in enumerate(bounded) if b.slot>=slot),len(bounded))
        bounded.insert(place,body)
        return replace(self,bodies=all_bodies,bounded=tuple(bounded),heads=tuple(heads),serial=self.serial+1)

def inspect(engine,frame):
    v=frame.state.vector
    if frame.done or v[4:9]!=(3,20,9,1,4) or v[1097]!=family.MONSTERS['REPTOMANCER']+1:return None
    raw=engine._raw
    if raw is not engine._source._current or raw.engine_steps!=frame.engine_steps:
        raise ValueError('Mismatched snake source')
    w=family.r3.ordinary.observer().inspect(engine._source._env)
    if len(w['rows'])!=5 or not w['undecided'] or w['over']:return None
    return w

def update(old,engine,w,action):
    slots=w['rows'];turn=w['turn'];moves=position(engine)['rows']
    if old is None:
        if w['physical_order']!=[1,2,4] or turn!=0:raise ValueError('Missing start of the snake encounter')
        old=Roster((),(-1,)*5,(),0,turn,'')
        for slot in (1,2,4):old=old.spawn(slot,slots[slot]['max'])
    elif turn!=old.turn:
        if turn!=old.turn+1 or action!=170:raise ValueError('Missing an original enemy turn')
        if old.boss_move=='REPTOMANCER_SUMMON':
            for slot in SUMMON_ORDER:
                m=moves[slot]
                if slots[slot]['targetable'] and m['move_name']=='DAGGER_STAB' and m['last_name']=='INVALID':
                    old=old.spawn(slot,slots[slot]['max'])
    expected=[b.slot if old.heads[b.slot]==b.identity else -1 for b in old.bounded]
    if expected!=w['physical_order']:raise ValueError(('Unverified original insertion',expected,w['physical_order']))
    if any(b.maximum!=slots[b.slot]['max'] for b in old.bodies if old.heads[b.slot]==b.identity):
        raise ValueError('Unverified replaced monster')
    return replace(old,turn=turn,boss_move=moves[2]['move_name'])

def active(roster):
    return roster is not None and len(roster.bodies)>7
