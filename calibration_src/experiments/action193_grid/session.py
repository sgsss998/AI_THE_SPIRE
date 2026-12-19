"""A193 facade. A checked public GRID click previews; only Confirm executes a physical choice."""
from dataclasses import dataclass, replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
from uuid import uuid4

from experiments.hand_binding_v3.model_env import _model_frame
from experiments.policy_event_integration.session import load_extension
from experiments.policy_grid_integration.session import ALLOWED_RELICS, BASIC_NAMES, TASK, monotone_bind, origin
from experiments.public_hand_fees.session import CompactPolicySession as FeeSession
from experiments.reward_ui_adapter.model_env import ModelFrame
from experiments.hand_binding_v3.hand_binding import Candidate
from silent_env.action193 import ACTION_COUNT, CHOICE_COUNT, POLICY_VERSION, choice_action, choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

HERE = Path(__file__).resolve().parent
MANIFEST = HERE/"build/8f4e12fa-3863-4262-9de4-b3a25e920dbb/BUILD.json"
PIN = "c211ddcff632c8e463c76061977ba30bfb94bc7742cf8c8490cfd48ca6ce5a37"
NO_ACTIONS = (False,) * ACTION_COUNT
ORIGINS = {"neow":{3,4}, "rest":{3}, "living_wall":{4}, "bonfire":{8}, "map":{8}}


@lru_cache(maxsize=1)
def witness():
    return load_extension(MANIFEST,PIN)


@lru_cache(maxsize=1)
def audit_fixture():
    from experiments.policy_grid_integration.verify import MANIFEST as fixture_manifest, MANIFEST_SHA
    return load_extension(fixture_manifest,MANIFEST_SHA)


@dataclass(frozen=True)
class GridEvidence:
    options: tuple  # (public card ID, upgrades, permanent deck position)
    task: str
    allowed: tuple
    source_kind: str


def layout(raw, live, previous, backend):
    """The UI-derived monotone mapping and all engine target positions must agree."""
    size=live["count"]
    task=live["task"]
    if not (60 < size <= CHOICE_COUNT and task in ORIGINS.get(previous,()) and
            live["required"]==1 and live["selected"]==0):
        return None
    g=raw.storage_state.blocks["global"][0]
    if (g["in_battle"] or g["screen"]!=4 or g["ascension"]!=20 or g["selection_task"]!=task
            or g["selection_required"]!=1 or g["selection_count"]!=0):
        return None
    held={r["id"] for r in raw.storage_state.blocks["relics"] if r["id"] is not None}
    choices=raw.choice_metadata["choices"]
    if (held-ALLOWED_RELICS or raw.choice_metadata["packet_sha256"]!=raw.packet_sha256 or
            raw.engine_steps!=live["steps"] or len(choices)!=size or len(live["rows"])!=size
            or raw.state.vector[1769]!=size or raw.bindings):
        return None
    if {i for i,x in enumerate(raw.backend_mask) if x} != set(range(81,81+size)):
        return None
    deck=tuple((backend.CARD_IDS[r["id"]],int(r["upgraded"])) for r in raw.storage_state.blocks["deck"] if r["id"] is not None)
    displayed=[]
    actual=[]
    for i,(row,(card,upgraded,target)) in enumerate(zip(choices,live["rows"])):
        source=row["source_ref"]
        face=(backend.CARD_IDS[card],int(upgraded))
        if (row["slot"]!=i or row["sim_action"]!=81+i or row["kind_name"]!="CARD" or not row["legal"]
                or source["container"]!="gc.info.toSelectCards.public_grid" or source["public_slot"]!=i
                or (row["card_identity"]["native_id"],row["parameters"][1])!=face
                or raw.raw_base[322+6*i:328+6*i]!=(1,card+1,int(upgraded),0,0,1)):
            return None
        displayed.append(face)
        actual.append(target)
    positions=monotone_bind(deck,displayed)
    if positions is None or positions!=tuple(actual):
        return None
    options=tuple((*face,ref) for face,ref in zip(displayed,positions))
    allowed=tuple(i for i,(name,_,_) in enumerate(options) if task!=8 or name in BASIC_NAMES)
    return GridEvidence(options,TASK[task],allowed,"bonfire_basic" if task==8 else previous)


def widen_mask(frame,raw):
    if frame.policy_mask is None:
        return None
    if raw is None or raw.engine_steps!=frame.engine_steps or len(frame.policy_mask)!=189:
        return None
    rows=raw.choice_metadata.get("choices")
    digest=raw.packet_sha256
    facts=(isinstance(digest,str) and len(digest)==64 and all(c in "0123456789abcdef" for c in digest)
           and raw.choice_metadata.get("packet_sha256")==digest and isinstance(rows,(tuple,list))
           and frame.done==raw.done and frame.state.vector[6]==raw.state.vector[6]
           and frame.state.vector[1761]==2 and frame.state.vector[1769]==raw.state.vector[1769])
    if (not facts or raw.state.vector[1761]!=2 or len(rows)!=raw.state.vector[1769]
            or any(r["described"] or r["legal"] for r in rows[60:])):
        return None
    return tuple(frame.policy_mask)+(False,)*4


def permitted(ids):
    ids=set(ids)
    return tuple(i in ids for i in range(ACTION_COUNT))


class CompactPolicySession:
    def __init__(self):
        self._legacy=FeeSession()
        self._inner=self._legacy._delegate
        self._source=self._inner._core._session
        self._lock=RLock()
        self._current=self._bound=self._raw=self._grid=self._pending=None
        self._state_version=self._legacy._version_name+"+public-hand-cost-icons-v1"

    def _sync(self,frame,previous):
        self._bound=frame
        self._grid=self._pending=None
        self._raw=self._source._current
        if frame.page=="GRID_UNVERIFIED" and frame.state.vector[6]==4:
            live=witness().describe(self._source._env)
            if live["active"]:
                self._grid=layout(self._raw,live,previous,self._source._backend)
            if self._grid is not None:
                return self._render()
        self._current=replace(frame,supported_actions=tuple(frame.supported_actions)+(False,)*4,
            policy_mask=widen_mask(frame,self._raw),
            action_version=POLICY_VERSION)
        return self._current

    def _render(self):
        f=self._bound
        pending=self._pending
        data=list(f.state.vector)
        options=self._grid.options
        data[28]=int(pending is not None)
        data[2683:2748]=[2]+[203+r[2] for r in options]+[0]*(CHOICE_COUNT-len(options))
        for i in range(len(options)):
            data[322+6*i+3]=int(i==pending)
            if pending is not None:data[322+6*i+5]=0
        allowed=(choice_action(i) for i in self._grid.allowed) if pending is None else (172,)
        self._current=replace(f,frame_id=str(uuid4()),page="GRID" if pending is None else "GRID_CONFIRM",
            state=replace(f.state,vector=tuple(data)),policy_mask=None,supported_actions=permitted(allowed),
            action_version=POLICY_VERSION,action_gaps=("native_grid_optional_inputs_not_fully_verified",))
        return self._current

    def _overflow(self,error):
        engine=self._source._env
        if engine is None or "probe capacity rejection: choice slot domain" not in str(error):
            raise error
        live=witness().describe(engine)
        if not live["active"] or live["count"]<=CHOICE_COUNT:
            raise error
        self._grid=self._pending=self._bound=self._raw=None
        self._current=ModelFrame(str(uuid4()),Candidate(self._state_version,(0,)*3118),None,NO_ACTIONS,
                (f"public_grid_capacity_{live['count']}_exceeds_{CHOICE_COUNT}",),"GRID_OVER_CAPACITY",
                False,engine.steps,action_version=POLICY_VERSION)
        return self._current

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            self._current=None
            return self._sync(self._legacy.reset(seed,ascension=ascension,final_act=final_act),None)

    def reset_fixture(self,request):
        with self._lock:
            self._current=None
            if request.get("op")=="replay_public_grid":
                return self._reset_grid(request)
            try:
                return self._sync(self._legacy.reset_fixture(request),None)
            except ValueError as err:
                return self._overflow(err)

    def _reset_grid(self,request):
        # Start from a new owned engine hierarchy. Fixture-only construction never runs on reset(seed).
        cards=request["cards"]
        previous=request["origin"]
        task=request["task"]
        if previous not in ("neow","rest","living_wall","bonfire") or type(task) is not int or task not in TASK:
            raise ValueError("Explicit reviewed fixture origin and task required")
        if not 0<len(cards)<=96 or any(len(c)!=2 or type(c[0]) is not str or type(c[1]) is not int or c[1] not in (0,1) for c in cards):
            raise ValueError("Explicit public card IDs and upgrades required")
        self._legacy=FeeSession()
        self._inner=self._legacy._delegate
        self._source=self._inner._core._session
        core=self._inner._core
        stack=self._inner.delegate
        stack._start(None)
        self._source._env=audit_fixture().make(cards,previous,task,59,66,99,[])
        self._source.previous_origin=previous
        try:
            raw=self._source._capture()
        except ValueError as err:
            return self._overflow(err)
        finally:
            self._source.previous_origin=None
        core._current=_model_frame(raw)
        f=self._inner._sync(stack._capture(core._current))
        return self._sync(self._publish_inner(f),previous)

    def _publish_inner(self,inner_frame):
        session=self._legacy
        return session._cost_projection(session._version(session._publish(inner_frame)))

    def _verify_bound(self):
        src=self._source
        if (self._legacy._current is not self._bound or self._legacy._source is not self._inner._current
                or src._current is not self._raw or src._env.steps!=self._raw.engine_steps):
            raise StaleFrameError("GRID and underlying engine must be the same decision")
        live=witness().describe(src._env)
        previous="bonfire" if self._grid.source_kind=="bonfire_basic" else self._grid.source_kind
        if not live["active"] or layout(self._raw,live,previous,src._backend)!=self._grid:
            raise StaleFrameError("GRID position or target binding changed")

    def _commit(self,frame):
        pos=self._pending
        grid=self._grid
        src=self._source
        sim=81+pos
        before=self._raw
        if not src._env.is_valid(sim):
            raise UnverifiedSemanticsError("Selected kernel choice is no longer valid")
        self._current=src._current=None
        if not src._env.step(sim) or src._env.steps!=before.engine_steps+1:
            raise InterfaceMismatch("GRID commit did not advance once")
        post=src._capture()
        core=self._inner._core
        core._current=_model_frame(post)
        stack=self._inner.delegate
        stack._transition=(before,sim,None)
        try:
            parent=stack._capture(core._current)
        finally:
            stack._transition=None
        # The legacy result verifier independently checks the exact deck slot and native exit page.
        self._inner._page=SimpleNamespace(grid=grid,source_kind=grid.source_kind)
        checked=self._inner._after_confirm(parent,frame,grid.options[pos])
        return self._sync(self._publish_inner(checked),None)

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            if f is None or type(frame_id) is not str or frame_id!=f.frame_id:
                raise StaleFrameError("Expected current unused A193 frame")
            if type(action_version) is not str or action_version!=POLICY_VERSION:
                raise InterfaceMismatch("Expected the versioned A193 contract")
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<ACTION_COUNT or not f.supported_actions[action_id]:
                raise UnverifiedSemanticsError("Action not supported on this frame")
            aid=int(action_id)
            if self._grid is not None:
                with (self._legacy._lock, self._inner._lock, self._inner.delegate._lock,
                      self._inner._core._lock, self._source._lock):
                    self._verify_bound()
                    if self._pending is None:
                        self._pending=choice_slot(aid)
                        return self._render()
                    return self._commit(f)
            previous=origin(self._source._current) if self._source._current is not None else None
            self._current=None
            try:
                following=self._legacy.step(aid,frame_id=self._bound.frame_id,action_version=self._bound.action_version)
            except ValueError as err:
                return self._overflow(err)
            return self._sync(following,previous)
