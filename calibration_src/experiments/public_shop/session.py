"""A page-faithful, opt-in shop adapter over the composed A20 policy runtime."""
from dataclasses import replace
from numbers import Integral
from threading import RLock
from uuid import uuid4

from experiments.policy_composed import ComposedPolicySession
from experiments.policy_grid_integration.session import (
    GridPolicySession, _GridPolicyCore, _GridSource, monotone_bind,
)
from experiments.reward_ui_adapter.model_env import BINDINGS, NUM_CHOICES
from silent_env.canonical_choices import ActionBinding
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

VERSION = "silent-shop-public-pages-v1-experiment"
ROW_START, ROW_END, WIDTH = 322, 706, 6
DOOR_KIND = 15  # model-only additional categorical value for the merchant's public entrance
SHOP = 8
GRID = 4
RING = schema()["enums"]["RelicId"]["RING_OF_THE_SNAKE"]


def check(condition, message):
    if not condition:
        raise InterfaceMismatch(message)


def row_at(vector, i):
    start = ROW_START + i * WIDTH
    return tuple(vector[start:start+WIDTH])


def shop_rows(vector):
    # Native orders affordable commands purge / cards / relics / potions.
    # All visible merchandise, including unaffordable items, stays in S.
    available, unavailable = [], []
    for slot in (13, *range(13)):
        row = row_at(vector, slot)
        if not row[0]:
            continue
        kind = 11 if slot == 13 else 1 if slot < 7 else 2 if slot < 10 else 3
        check(row[0] == kind and 0 < row[3] == int(row[3]), "Invalid shelf row/price")
        clickable = vector[2] >= row[3]
        (available if clickable else unavailable).append((slot, (*row[:5], int(clickable))))
    return available + unavailable


def with_rows(vector, rows, refs=None):
    check(len(vector) == 3118 and len(rows) <= 64, "Unexpected shop dimensions")
    data = list(vector)
    data[ROW_START:ROW_END] = [v for row in rows for v in row] + [0]*((64-len(rows))*WIDTH)
    data[NUM_CHOICES] = len(rows)
    refs = [] if refs is None else list(refs)
    start, size = BINDINGS["offset"], BINDINGS["size"]
    data[start:start+size] = [2] + refs + [0]*(size-1-len(refs))
    return tuple(data)


def door(vector, remembered):
    rows = [(DOOR_KIND,0,0,0,0,1)]
    rows.extend((*row[:4],1,0) for row in remembered)
    data = list(with_rows(vector,rows))
    data[NUM_CHOICES] = 1
    return tuple(data)


def deck_rows(source):
    return tuple((r["id"], int(r["upgraded"])) for r in source.storage_state.blocks["deck"] if r["id"] is not None)


class _ShopSource(_GridSource):
    """The private action IDs here bind source rows; only the facade exposes commands."""
    def _capture(self):
        source = super()._capture()
        g = source.storage_state.blocks["global"][0]
        self.shop_grid = None
        if source.done or g["in_battle"] or g["room"] != 0 or g["ascension"] != 20:
            return source
        rows = source.choice_metadata["choices"]
        if g["screen"] == SHOP:
            slots = range(15)
            container = "displayed_shop_slots"
        elif g["screen"] == GRID and g["selection_task"] == 4 and g["selection_required"] == 1 and g["selection_count"] == 0:
            slots = range(len(rows))
            container = "gc.info.toSelectCards.public_grid"
            check(0 < len(rows) <= 60, "Unsupported shop purge capacity")
            deck = deck_rows(source)
            options = tuple((int(r["parameters"][0])-1, int(r["parameters"][1])) for r in rows)
            mapping = monotone_bind(deck,options)
            check(mapping is not None, "Cannot bind shop grid occurrence")
            self.shop_grid = tuple(mapping)
        else:
            return source
        check(len(rows)==len(slots) and source.choice_metadata["packet_sha256"]==source.packet_sha256,
              "Shelf descriptions from another capture")
        additions = []
        for i,r in zip(slots,rows):
            check(r["slot"]==i and r["sim_action"]==81+i and r["source_ref"]["container"]==container and
                  bool(source.backend_mask[81+i])==r["legal"], "Shop source or same-frame legal bit changed")
            if r["legal"]:
                additions.append(ActionBinding(110+i,81+i,"shop_internal_slot",i))
        check(not any(b.simulator_id in range(81,145) for b in source.bindings), "Duplicate shop bindings")
        self._current = replace(source,bindings=source.bindings+tuple(additions),
                                gaps=("native_shop_actions_partial",))
        return self._current


class _ShopCore(_GridPolicyCore):
    def __init__(self):
        self._session = _ShopSource()
        self._current = None
        self._lock = RLock()


class ShopPolicySession(GridPolicySession):
    def __init__(self):
        self._core = _ShopCore()
        self.delegate = ComposedPolicySession(delegate=self._core)
        self._lock = RLock()
        self._current = self._parent = self._page = None
        self._result_action = None
        self._shop_reset()

    def _shop_reset(self):
        self.shop_page = None
        self._remembered = ()
        self._pending = None
        self._price = None
        self._commands = {}

    def _publish(self, page, vector, commands):
        frame = self._parent
        self.shop_page = page
        self._commands = commands
        self._current = replace(frame,frame_id=str(uuid4()),page=page,policy_mask=None,
            state=replace(frame.state,state_version=VERSION,vector=tuple(vector)),
            supported_actions=tuple(i in commands for i in range(189)),
            action_gaps=("shop_potions_relics_cancel_and_full_native_mask_unverified",))
        return self._current

    def _tag(self, frame):
        if frame.state.state_version != VERSION:
            frame = replace(frame,state=replace(frame.state,state_version=VERSION))
        self._current = frame
        return frame

    def _door(self):
        v = self._parent.state.vector
        return self._publish("SHOP_ROOM",door(v,self._remembered),{110:"open",171:14})

    def _shelf(self):
        v = self._parent.state.vector
        source = self._core._session._current
        merchandise = shop_rows(v)
        commands = {178:"close"}
        relic_set = {r["id"] for r in source.storage_state.blocks["relics"] if r["id"] is not None}
        ordinary = not (relic_set - {RING})
        for index,(slot,row) in enumerate(merchandise):
            if not ordinary or not row[5] or not source.backend_mask[81+slot]:
                continue
            if slot == 13 or slot < 7 and v[22] < 60:
                commands[110+index] = slot
        self._remembered = tuple(row for _,row in merchandise)
        return self._publish("SHOP_SCREEN",with_rows(v,self._remembered),commands)

    def _grid(self):
        v = list(self._parent.state.vector)
        refs = self._core._session.shop_grid
        check(refs is not None and v[6]==GRID, "Purge selection moved")
        # The pinned engine pays on entering GRID. Native pays only on final confirm.
        v[2] += self._price
        has_pick = self._pending is not None
        v[28] = int(has_pick)
        rows = []
        for i,r in enumerate(refs):
            raw = row_at(v,i)
            check(raw[0]==1 and raw[5]==1,"Invalid purge option")
            rows.append((*raw[:3],int(i==self._pending),0,int(not has_pick)))
        commands = {172:"confirm"} if has_pick else {110+i:("pick",i) for i in range(len(refs))}
        return self._publish("SHOP_GRID_CONFIRM" if has_pick else "SHOP_GRID",
                             with_rows(v,rows,[203+x for x in refs]),commands)

    def _sync(self, parent):
        self._shop_reset()
        if not parent.done and parent.page=="DELEGATED" and parent.state.vector[6]==SHOP:
            self._parent=parent
            self._page=self._result_action=None
            return self._door()
        return self._tag(super()._sync(parent))

    def _execute(self,slot):
        previous = self._parent
        self._current = None
        self._parent = self.delegate.step(110+slot,frame_id=previous.frame_id,
                                          action_version=previous.action_version)
        return self._parent

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            if self.shop_page is None:
                return self._tag(super().step(action_id,frame_id=frame_id,action_version=action_version))
            current = self._current
            if current is None or type(frame_id) is not str or current.frame_id != frame_id:
                raise StaleFrameError("Expected unused shop frame")
            if type(action_version) is not str or action_version != POLICY_VERSION:
                raise InterfaceMismatch("Unexpected A189 version")
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or action_id not in self._commands:
                raise UnverifiedSemanticsError("Unsupported purchase, action or page")
            if self.delegate._current is not self._parent:
                raise StaleFrameError("Parent session changed during shop")
            self.delegate._provider.peek()
            op = self._commands[action_id]
            if op=="open":
                return self._shelf()
            if op=="close":
                return self._door()
            if isinstance(op,tuple):
                self._pending = op[1]
                return self._grid()
            pre = self._parent.state.vector
            if op=="confirm":
                chosen = self._core._session.shop_grid[self._pending]
                deck = list(deck_rows(self._core._session._current))
                deck.pop(chosen)
                parent = self._execute(self._pending)
                check(parent.state.vector[2]==pre[2] and parent.state.vector[6]==SHOP and
                      tuple(deck)==deck_rows(self._core._session._current),"Purge settlement mismatch")
                self._pending=self._price=None
                return self._shelf()
            row = row_at(pre,op)
            parent = self._execute(op)
            post = parent.state.vector
            if op == 14:
                check(post[6]==5 and post[2]==pre[2],"Shop exit did not reach map")
                return self._sync(parent)
            check(post[2]==pre[2]-row[3],"Shop debit differs from quote")
            if op == 13:
                check(post[6]==GRID and post[706:898]==pre[706:898],"Purge service changed deck before confirm")
                self._price=int(row[3])
                return self._grid()
            n=int(pre[22])*2
            check(post[6]==SHOP and post[22]==pre[22]+1 and post[706:706+n]==pre[706:706+n]
                  and post[706+n:708+n]==row[1:3] and not row_at(post,op)[0],"Bought card or purchased slot differs")
            return self._shelf()
