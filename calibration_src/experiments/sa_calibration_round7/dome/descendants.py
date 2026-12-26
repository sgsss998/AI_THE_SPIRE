"""Keep all original target positions when either large child of Slime Boss splits."""
from dataclasses import dataclass,replace

from ..combat_edges.last_stops.poison_split import descendants as base
from ..deep_state.gremlin_leader.session import target_id
from .session import DOME,HIDDEN,reader
from ..oracles.dome import MOVES

ordinary=base.ordinary
HOUSE=base.base
LARGE=HOUSE.CHILDREN
MEDIUM=tuple(ordinary.MONSTERS[n]+1 for n in ("SPIKE_SLIME_M","ACID_SLIME_M"))
# Positions are read from the kernel's original-game list, including vanished parents.
ORDERS=((0,-1,1,-1,2),(0,2,-1,-1,3))
SCREENS=("DELEGATED","SETUP_HAND","R7_COMBAT_SINGLE_HAND")
SPLITS=tuple(MOVES.index(s) for s in ("SPIKE_SLIME_L_SPLIT","ACID_SLIME_L_SPLIT"))


@dataclass(frozen=True)
class Split:
    side:int
    floor:int
    size:int
    boss:tuple
    parent:tuple


def sign(engine,frame):
    v=frame.state.vector
    r=HOUSE.ROWS(v)
    if (frame.done or v[4:9]!=(1,20,9,1,7) or (r[0][0],r[1][0],r[2][0])!=(LARGE[0],HOUSE.INVALID,LARGE[1])
            or any(z[0] for z in r[3:])):
        return ()
    hidden=DOME in v[32:112:2]
    raw=reader().read(engine._source._env,frame.engine_steps) if hidden else None
    return tuple(j for j,i in enumerate((0,2)) if r[i][1]>0 and
                 (r[i][7]==HOUSE.SPLIT_INTENT and not hidden or hidden and raw[i][:3]==list(r[i][:3])
                  and raw[i][3]==SPLITS[j] and r[i][7]==HIDDEN))


def lineage(a,b,previous,side,boss):
    old=HOUSE.ROWS(a)
    new=HOUSE.ROWS(b)
    parent=old[2*side]
    other=old[2*(1-side)]
    child_slots=(0,1) if side==0 else (2,3)
    other_slot=2 if side==0 else 0
    ghost=3 if side==0 else 1
    if (new[ghost][:7]!=(HOUSE.INVALID,0,0,0,1,0,0) or not boss or parent[0]!=LARGE[side]
            or a[3:10]!=b[3:10] or b[902]!=a[902]+1 or other[0]!=LARGE[1-side]
            or other[2]!=new[other_slot][2] or not 0<new[other_slot][1]<=other[1]
            or other[1]-new[other_slot][1] not in (0,other[base.POISON]) or any(new[4])):
        return None
    hp=parent[1]-parent[base.POISON]
    if not 0<hp<=parent[2]//2 or any(new[j][:3]!=(MEDIUM[side],hp,hp) for j in child_slots):
        return None
    gone=(parent[0],0,parent[2],0,1,0,0,*parent[7:10],*([0]*42))
    return Split(side,int(b[3]),int(hp),boss[1],gone)


def attach(owner,engine):
    node=owner
    while not isinstance(node,ordinary.r3.TransitionSession):
        node=next((vars(node)[k] for k in ("delegate","base","owner") if k in vars(node)),None)
        if node is None:raise ordinary.r3.InterfaceMismatch("Missing physical combat owner")
    pages=node.pages
    previous=pages._publish
    if pages._source is not None or getattr(pages,"_r7_descendant_order",False):
        raise ordinary.r3.InterfaceMismatch("Attach before reset")
    prior_mark=None
    pending=()
    def publish(frame):
        nonlocal prior_mark,pending
        before=pages._source
        last_sign=pending
        last_boss=getattr(pages,"_split_boss_row",None)
        output=previous(frame)
        mark=prior_mark;prior_mark=None;pending=()
        engine._r7_following_split=None
        v=frame.state.vector
        if frame.done or pages._source is not frame or frame.page not in SCREENS or v[4:9]!=(1,20,9,1,7):
            return output
        raw=engine._raw
        if (raw is not engine._source._current or raw.engine_steps!=frame.engine_steps or
                v[993:1253]!=raw.raw_base[993:1253]):
            return output
        pending=sign(engine,frame)
        if before is None or before.state.vector[3:8]!=v[3:8]:
            return output
        rows=HOUSE.ROWS(v)
        ids=tuple(z[0] for z in rows)
        if ids==(MEDIUM[0],MEDIUM[0],LARGE[1],HOUSE.INVALID,0):
            side=0
        elif ids==(LARGE[0],HOUSE.INVALID,MEDIUM[1],MEDIUM[1],0):
            side=1
        else:return output
        witness=ordinary.r3.ordinary.observer().inspect(engine._source._env)
        actors=witness["rows"]
        if (tuple(witness["physical_order"])!=ORDERS[side] or len(actors)!=4 or witness["steps"]!=frame.engine_steps
                or witness["has_horn"] or witness["has_specimen"] or witness["card_queue"] or witness["end_queued"] or witness["turn_ended"]
                or any((m["hp"],m["max"],m["block"])!=z[1:4] or m["targetable"]!=bool(z[6]) or
                       m["half_dead"] or m["escaping"] or m["will_escape"] for m,z in zip(actors,rows))):
            return output
        if (mark is None or mark.side!=side or mark.floor!=v[3] or mark.size!=rows[(0,2)[side]][2]):
            if (side not in last_sign or getattr(pages,"_last_action",None)!=170 or not before.supported_actions[170]
                    or frame.engine_steps!=before.engine_steps+1):
                return output
            mark=lineage(before.state.vector,v,before,side,last_boss)
        if mark is None:return output
        prior_mark=mark
        if getattr(engine,"_r7_native_slimes",None) is not None:
            return output
        engine._r7_following_split=mark
        if (frame.page!="DELEGATED" or frame.action_gaps or frame.policy_mask!=frame.supported_actions
                or not witness["in_battle"] or witness["over"] or not witness["undecided"]):
            return output
        hand=witness["input"]==2 and raw.hand_order.active
        dead={j for j,m in enumerate(actors) if not m["targetable"]}
        if (not (hand or witness["input"]==1 and not witness["queue"]) or
            any(m["hp"] or m["block"] or set(m["powers"])-ordinary.RESIDUAL for j,m in enumerate(actors) if j in dead)
                or not ordinary.checked_bindings(frame,raw,engine._source._env,dead,hand)):
            return output
        gaps=("additional_hand_replacement_unverified",) if hand and raw.hand_order.selected else ()
        pages.phase=ordinary.r3.phase.CLEAR
        pages._current=replace(output,supported_actions=frame.supported_actions,policy_mask=None if gaps else frame.policy_mask,
                               action_gaps=gaps)
        return pages._current
    pages._r7_descendant_order=True
    pages._publish=publish
    return PhysicalRows(owner,engine)


class PhysicalRows(base.NativeRows):
    def _project(self,frame):
        self._reverse=None;self._latest=frame
        mark=getattr(self.engine,"_r7_following_split",None)
        if mark is None:return frame
        rows=HOUSE.ROWS(frame.state.vector)
        order=ORDERS[mark.side]
        ghosts=iter((mark.parent,mark.boss) if mark.side==0 else (mark.boss,mark.parent))
        visible=[rows[j] if j>=0 else next(ghosts) for j in order]
        values=list(frame.state.vector)
        values[993:1253]=[v for row in visible for v in row]
        values[1770]=len(order)
        self._reverse={target_id(action,order):action for action,on in enumerate(frame.supported_actions) if on}
        if None in self._reverse or len(self._reverse)!=sum(frame.supported_actions):
            raise ordinary.r3.InterfaceMismatch("A public slime label does not select a single physical object")
        mask=tuple(i in self._reverse for i in range(len(frame.supported_actions)))
        self._latest=replace(frame,state=replace(frame.state,vector=tuple(values)),supported_actions=mask,
                             policy_mask=mask if frame.policy_mask is not None else None)
        return self._latest
