"""SETUP's public single-select screen over the source-bound compact audit environment."""
from dataclasses import dataclass, replace
from numbers import Integral
from pathlib import Path
from threading import RLock
from uuid import uuid4

from experiments.hand_binding_v3.hand_binding import Layout
from experiments.hand_binding_v3.model_env import PolicySession
from experiments.policy_composed import ComposedPolicySession
from experiments.policy_event_integration.session import _EventSource, load_extension
from experiments.public_action_memory_v1.memory import Action, MemoryGap, need
from experiments.public_action_memory_v1.policy import PublicMemoryProvider, _view
from silent_env.canonical_choices import ActionBinding
from silent_env.interface import InterfaceMismatch
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

VERSION = "silent-compact-composed-setup-confirm-v1"
MANIFEST = Path(__file__).resolve().parent/"build/fec3f4b4-b045-4d5d-a814-b19f08805b38/BUILD.json"
BUILD = "8f5a381598588d9e64a94b7895daa6a11c676b3db7962d9211f30831a7a93044"


def require(value,why):
    if not value:
        raise InterfaceMismatch(why)


def advance(layout, aid):
    if aid == 179 and layout.selected:
        return layout.advance(179)
    if 110 <= aid < 110 + len(layout.remaining):
        if layout.selected:
            # Choosing a different card restores the old choice at the right edge.
            layout = layout.advance(179)
        return layout.advance(aid)
    raise UnverifiedSemanticsError("No card in the displayed row")


def setup_layout(source):
    meta = source.choice_metadata
    selection = meta["selection"]
    if not selection["combat_select_active"] or selection["task_name"] != "SETUP":
        return None
    n = len(meta["choices"])
    require(meta["packet_sha256"] == source.packet_sha256 and not source.hand_order.active,
            "SETUP rows belong to a different observation")
    require(source.storage_state.blocks["global"][0]["in_battle"] and not selection["multi_task"]
            and selection["input_state"] == 2 and selection["pick_count"] == 1
            and not selection["can_pick_zero"] and not selection["can_pick_any_number"]
            and not selection["selected_original_slots_in_order"],"Unsupported single-card task")
    if not (2 <= n <= 10 and {i for i,v in enumerate(source.backend_mask) if v} == set(range(81,81+n))):
        return None
    hand = source.raw_base
    for i,row in enumerate(meta["choices"]):
        require(row["kind_name"] == "CARD" and row["legal"] and row["described"]
                and row["slot"] == row["source_ref"]["public_slot"] == i and row["sim_action"] == 81+i
                and row["source_ref"]["container"] == "bc.cards.hand"
                and row["card_identity"]["observation_id"] == int(hand[1253+6*i])
                and row["parameters"][:2] == hand[1253+6*i:1255+6*i], "Unbound SETUP hand item")
    return Layout(tuple(range(n)),())


@dataclass(frozen=True)
class Commit:
    source_id: str
    layout: Layout
    moves: tuple


class _Source(_EventSource):
    def __init__(self):
        super().__init__()
        self.committer = load_extension(MANIFEST,BUILD)
        self.commit = None

    def _capture(self):
        source = super()._capture()
        layout = setup_layout(source)
        if layout is not None:
            require(not source.bindings,"Conflicting SETUP action implementation")
            bindings = tuple(ActionBinding(110+i,81+i,"setup_private_commit",i) for i in layout.remaining)
            self._current = replace(source,bindings=bindings,gaps=("setup_requires_public_confirmation",))
        return self._current

    def step(self,policy_id,*,frame_id):
        with self._lock:
            context = self.commit
            if context is None:
                return super().step(policy_id,frame_id=frame_id)
            before = self._current
            if before is None or frame_id != context.source_id or before.frame_id != frame_id:
                raise StaleFrameError("Changed SETUP decision")
            chosen, = context.layout.selected
            require(policy_id == 110+chosen and setup_layout(before) is not None,
                    "SETUP commit does not address the selected occurrence")
            self._current = None
            self.committer.commit(self._env,before.engine_steps,context.layout.remaining+(chosen,))
            return self._capture()


class _Core(PolicySession):
    def __init__(self,source_class=_Source):
        self._session = source_class()
        self._current = None
        self._lock = RLock()


class _Memory(PublicMemoryProvider):
    """Replay the visible preview and undo when the one engine transaction commits."""
    def __init__(self,source):
        super().__init__(source._backend)
        self.source_env = source

    def step(self,previous_source,binding146,current_source):
        context = self.source_env.commit
        if context is None or self.memory is None:
            return super().step(previous_source,binding146,current_source)
        try:
            need(previous_source is self.source and previous_source.frame_id == context.source_id and
                 current_source.engine_steps == previous_source.engine_steps+1 and
                 binding146 == 81+context.layout.selected[0], "Wrong committed history input")
            original,_ = _view(previous_source,self.backend,self.run)
            after,_ = _view(current_source,self.backend,self.run)
            before = original
            layout = setup_layout(previous_source)
            for aid, receipt in context.moves:
                # A single full-row switch means restore the prior selection, then pick the clicked row.
                effects = (179,aid) if aid != 179 and layout.selected else (aid,)
                for i, code in enumerate(effects):
                    layout = layout.advance(code)
                    view = replace(original,observation=receipt+"."+str(i),
                                   hand=tuple(original.hand[s] for s in layout.remaining),
                                   chosen=tuple(original.hand[s] for s in layout.selected),
                                   hand_attributes=tuple(original.hand_attributes[s] for s in layout.remaining))
                    op = Action("undo",0) if code == 179 else Action("pick",code-110)
                    self.memory.accept(before,op,view,evidence=receipt)
                    before = view
            need(layout == context.layout, "Public history and clicked occurrence disagree")
            self.memory.accept(before,Action("confirm"),after,evidence=current_source.packet_sha256)
        except (MemoryGap,ValueError,IndexError,KeyError) as exc:
            self.reason = str(exc)
            self.memory = None
        self.source = current_source


class SetupPolicySession(ComposedPolicySession):
    """Ordinary reset/step interface. Virtual clicks consume zero game steps."""
    def __init__(self,core=None):
        super().__init__(delegate=_Core() if core is None else core)
        self._backend = self._delegate._session
        self._memory = _Memory(self._backend)
        self._layout = None
        self._base_page = None
        self._moves = []

    def _state_version(self,source):
        return VERSION

    def _capture(self,source):
        parent = super()._capture(source)
        self._layout = setup_layout(self._backend._current)
        self._base_page = parent
        self._moves = []
        return self._render() if self._layout is not None else parent

    def _render(self):
        layout = self._layout
        v = list(self._base_page.state.vector)
        n = len(layout.remaining)+len(layout.selected)
        require(len(v)==3118 and v[2683:2684+n]==[2,*range(1,n+1)] and v[27:29]==[1,0],
                "Unexpected backing selection shape")
        v[28] = len(layout.selected)
        v[2684:2684+n] = layout.ranks()
        for slot in range(n):
            chosen = int(slot in layout.selected)
            v[1253+6*slot+5] = chosen
            v[322+6*slot+3] = chosen
            # A selected backing row can be undone; all remaining rows can be selected/swapped.
        allowed = set(range(110,110+len(layout.remaining)))
        if layout.selected:
            allowed.update((172,179))
        self._current = replace(self._base_page,frame_id=str(uuid4()),policy_mask=None,
                state=replace(self._base_page.state,vector=tuple(v)),page="SETUP_HAND",
                supported_actions=tuple(i in allowed for i in range(189)),
                action_gaps=("setup_optional_controls_outside_observed_scope",))
        return self._current

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            if self._layout is None:
                return super().step(action_id,frame_id=frame_id,action_version=action_version)
            frame = self._current
            if frame is None or type(frame_id) is not str or frame.frame_id != frame_id:
                raise StaleFrameError("Expected unused SETUP decision")
            if type(action_version) is not str or action_version != POLICY_VERSION:
                raise InterfaceMismatch("Wrong policy action coordinates")
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0 <= action_id < 189:
                raise UnverifiedSemanticsError("Expected integer A189")
            aid = int(action_id)
            if not frame.supported_actions[aid]:
                raise UnverifiedSemanticsError("SETUP action unavailable")
            self._provider.peek()  # Verifies the actual live state, public data and action mask.
            if self._backend._current.frame_id != self._source_id:
                raise StaleFrameError("Underlying SETUP changed")
            if aid != 172:
                self._layout = advance(self._layout,aid)
                self._moves.append((aid,frame.frame_id))
                return self._render()
            chosen, = self._layout.selected
            self._backend.commit = Commit(self._source_id,self._layout,tuple(self._moves))
            self._current = self._base_page
            try:
                return super().step(110+chosen,frame_id=self._base_page.frame_id,action_version=action_version)
            finally:
                self._backend.commit = None
