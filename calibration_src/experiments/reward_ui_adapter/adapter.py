"""Experimental OBS4 reward-page projection. Host owns one backend exclusively."""
from dataclasses import dataclass
from math import isfinite
from threading import RLock
from uuid import uuid4

VERSION = "silent-monster-reward-pages-v1"
START, END, WIDTH = 322, 706, 6
CARD, POTION, GOLD, EXIT, BUNDLE = 1, 3, 4, 6, 15
OVERVIEW, OFFER, MAP = 2, 10, 5


class Unsupported(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Unsupported(reason)


@dataclass(frozen=True)
class Packet:
    """Adapter-private actual engine data. Never returned to a policy."""
    step_count: int
    base: tuple
    mask146: tuple
    relic_ids: tuple
    event: bool = False

    @classmethod
    def from_fixture(cls, response):
        require(response.get("ok") is True and response["terminal"] is False, "unavailable fixture")
        state, policy = response["public_snapshot"], response["policy"]
        require(policy["observation_version"] == 4 and state["character"] == "THE_SILENT"
                and state["ascension"] == 20 and not state["in_battle"], "unsupported screen or character")
        return cls(response["step"], tuple(policy["obs1761"]), tuple(policy["mask146"]),
                   tuple(r["id"] for r in state["relics"]))


@dataclass(frozen=True)
class RewardView:
    """The complete public return of this experiment. No hidden backend token."""
    base1761: tuple
    mask189: tuple
    page: str
    unknown_actions: tuple
    version: str = VERSION
    training_eligible: bool = False


@dataclass(frozen=True)
class Frame:
    # Token belongs to the driver and carries no hidden slot/index/hash.
    token: tuple
    policy: RewardView


@dataclass(frozen=True)
class Exit:
    next_page: str = "MAP"
    training_eligible: bool = False


def read_rows(packet):
    b,m=packet.base,packet.mask146
    require(len(b)==1761 and all(type(x) in (int,float) and isfinite(x) for x in b), "invalid OBS4")
    require(len(m)==146 and all(type(x) is int and x in (0,1) for x in m), "invalid A146 mask")
    require(not packet.event and b[5]==20 and b[6]==OVERVIEW and b[7]==0 and b[8]==5 and b[31]==1,
            "ordinary A20 monster rewards required")
    require(b[1697]==2 and b[16] in range(6) and b[22] in range(97),
            'invalid Silent identity or capacities')
    require(packet.relic_ids in ((),("Ring of the Snake",)) and b[23]==len(packet.relic_ids),
            "unreviewed reward-modifying relic")
    require(type(packet.step_count) is int and packet.step_count>=0, "invalid step count")
    parsed={CARD:[],GOLD:[],POTION:[],EXIT:[]}
    for i in range(64):
        row=tuple(b[START+WIDTH*i:START+WIDTH*(i+1)])
        if not any(row):
            require(m[81+i]==0,"missing choice row")
            continue
        kind,v,upgrade,group,other,valid=row
        require(kind in parsed and valid==m[81+i] and valid in (0,1), "unreviewed reward choice")
        require(all(int(x)==x for x in row) and group==0 and other==0, "unreviewed group or choice encoding")
        require((kind==CARD and v>0 and upgrade in (0,1)) or
                (kind==EXIT and v==upgrade==0) or
                (kind in (POTION,GOLD) and v>0 and upgrade==0), "malformed reward row")
        parsed[kind].append((81+i,row))
    require(len(parsed[EXIT])==1 and len(parsed[GOLD])<=1 and len(parsed[POTION])<=1,
            "unreviewed reward combination")
    require(not any(m[:50]) and not m[80] and not m[145], "unexpected reward controls")
    return parsed


class RewardSession:
    """Provider.peek() is read-only. Provider.step(a146) returns the next Packet."""
    def __init__(self, provider):
        self._provider=provider
        self._id=uuid4().hex
        self._epoch=0
        self._lock=RLock()
        self._open=False
        self._memory=()
        self._active=True
        self._packet=provider.peek()
        self._publish()

    def _publish(self):
        p=self._packet; parsed=read_rows(p)
        require(not self._open or bool(parsed[CARD]),"card bundle is gone")
        if self._memory:
            require(self._memory==tuple(r[:5] for _,r in parsed[CARD]),"remembered reward changed")
        projected=list(p.base)
        projected[START:END]=[0]*(END-START)
        projected[6]=OFFER if self._open else OVERVIEW
        actions={}; unknown=set()
        def bind(slot, row, effect, engine_id=None, permitted=True):
            require(slot<60,"A189 choice capacity exceeded")
            begin=START+WIDTH*slot
            projected[begin:begin+WIDTH]=[*row[:5],int(permitted)]
            if permitted: actions[110+slot]=(effect,engine_id)
            else: unknown.add(110+slot)

        if self._open:
            for slot,(eid,row) in enumerate(parsed[CARD]):
                bind(slot,row,"card",eid,bool(row[5]) and p.base[22] < 96)
            actions[177]=("back",None)
        else:
            n=0
            for kind in (GOLD,POTION):
                for eid,row in parsed[kind]:
                    # Full inventory requires separate native selection/no-op semantics.
                    capacity=int(p.base[16]);require(0<=capacity<=5,"invalid potion capacity")
                    has_space=0 in p.base[17:17+capacity]
                    bind(n,row,"gold" if kind==GOLD else "potion",eid,
                         bool(row[5]) and (kind!=POTION or has_space))
                    n+=1
            if parsed[CARD]:
                bind(n,(BUNDLE,0,0,0,0),"open"); n+=1
            # Previously PUBLIC card identities survive stepping back to overview.
            # Rows here are labeled memory with arg3=1 and never actionable.
            for slot,row in enumerate(self._memory,start=n):
                require(slot<64,"public memory over capacity")
                pos=START+WIDTH*slot
                projected[pos:pos+WIDTH]=[*row[:4],1,0]
            eid,row=parsed[EXIT][0]
            if row[5]: actions[171]=("proceed",eid)
            else: unknown.add(171)
        # Inventory controls vary by native potion. No held-potion action was
        # dispatched/paired in these reward-page experiments. Block the family.
        for slot in range(int(p.base[16])):
            if p.base[17+slot]:
                unknown.update([70+slot,105+slot])
        self._actions=actions
        self._frame=Frame((self._id,self._epoch), RewardView(tuple(projected),
                          tuple(int(i in actions) for i in range(189)),
                          "CARD_REWARD" if self._open else "COMBAT_REWARD",tuple(sorted(unknown))))

    def frame(self):
        with self._lock:
            require(self._active,"reward session has ended")
            return self._frame

    def step(self, action, *, token):
        with self._lock:
            require(self._active and type(token) is tuple and len(token)==2 and
                    type(token[0]) is str and type(token[1]) is int and token==self._frame.token,
                    "stale reward frame")
            require(type(action) is int and action in self._actions,"unsupported or illegal reward action")
            before=self._packet
            require(self._provider.peek()==before,"backend changed since this decision")
            kind,eid=self._actions[action]
            self._epoch+=1
            self._active=False  # Any uncertain backend dispatch invalidates the old token.
            if kind=="open":
                self._open=True
                self._memory=tuple(r[:5] for _,r in read_rows(before)[CARD])
            elif kind=="back":
                self._open=False
            else:
                after=self._provider.step(eid)
                require(after.step_count==before.step_count+1,"reward dispatch step mismatch")
                if kind=="proceed":
                    require(len(after.base)==1761 and after.base[6]==MAP and after.base[7]==0,
                            "unexpected screen after leaving ordinary reward")
                    return Exit()
                self._packet=after
                if kind=="card":
                    self._memory=()
                    self._open=False
                self._check_receipt(kind,eid,before,after)
            self._publish()
            self._active=True
            return self._frame

    def _check_receipt(self, kind, eid, before, after):
        old,new=read_rows(before),read_rows(after)
        require(before.relic_ids==after.relic_ids,"unexpected relic change")
        slot=eid-81
        chosen=before.base[START+WIDTH*slot:START+WIDTH*(slot+1)]
        kind_id={"gold":GOLD,"potion":POTION,"card":CARD}[kind]
        for key in (GOLD,POTION,CARD):
            expected=[] if key==kind_id else [row[:5] for _,row in old[key]]
            require([row[:5] for _,row in new[key]]==expected,"remaining reward mismatch")
        require(after.base[2]==before.base[2]+(chosen[1] if kind=="gold" else 0),"gold receipt mismatch")
        deck=int(before.base[22])
        require(0<=deck<=96 and after.base[22]==deck+(kind=="card"),"deck count mismatch")
        require(after.base[706:706+deck*2]==before.base[706:706+deck*2],"permanent deck reordered")
        if kind=="card":
            require(after.base[706+deck*2:708+deck*2]==tuple(chosen[1:3]),"incorrect permanent card")
        capacity=int(before.base[16])
        slots=list(before.base[17:17+capacity]);expected=list(slots)
        if kind=="potion": expected[slots.index(0)]=chosen[1]
        require(list(after.base[17:17+capacity])==expected,"potion receipt mismatch")
