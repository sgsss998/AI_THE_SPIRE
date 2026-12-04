"""Isolated adapter for three public, immediate, resource-only A20 event options."""
from dataclasses import replace
from threading import RLock

from experiments.common_relic193.rules import relic_id
from experiments.golden_loot193.session import IdolSetup
from experiments.policy_neow_cards.session import require
from experiments.public_event_values.projection import IDS, Unsupported, from_native
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION
from silent_env.runtime import StaleFrameError
from silent_env.silent_a20 import PolicyEngine, make_session as base_session

RULES = {
    "Big Fish": (1, 3),
    "World of Goop": (1, 2),
    "The Cleric": (0, 3),
}
EVENT_NAMES = {IDS[name] + 1: name for name in RULES}
RELIC_CLASSES = {
    "RING_OF_THE_SNAKE": "SnakeRing",
    "NEOWS_LAMENT": "NeowsLament",
    "GOLDEN_IDOL": "GoldenIdol",
    "HOVERING_KITE": "HoveringKite",
    "WHETSTONE": "Whetstone",
    "BLACK_STAR": "BlackStar",
    "PHILOSOPHERS_STONE": "PhilosopherStone",
    "AKABEKO": "Akabeko",
}
ORDINARY_RELICS = {relic_id(name) for name in RELIC_CLASSES}
FEATURE = "+typed-resource-event-result-v1"
EMPTY_RESULT = "verified_empty_resource_event_result"


def project_retail(game):
    """The installed English CM lowercases command-list labels while preserving the UI typography."""
    options = game.get("screen_state", {}).get("options", [])
    labels = [row.get("label") for row in options if row.get("disabled") is False]
    choices = game.get("choice_list")
    if (not isinstance(choices, list) or len(choices) != len(labels)
            or not all(isinstance(q,str) and isinstance(p,str) and (q == p or q == p.lower())
                       for q,p in zip(choices,labels))):
        raise Unsupported("Public command labels and option order differ")
    return from_native(dict(game,choice_list=labels))


def checked_options(v):
    name = EVENT_NAMES.get(v[9])
    if (not name or v[4:9] != (1, 20, 1, 0, 3) or v[3] < 1 or not 0 < v[0] <= v[1]
            or v[2] < 0 or v[2968:2970] != (2, 0)):
        return None
    size = int(v[23])
    if (not 1 <= size <= 40 or not set(v[32:32+2*size:2]) <= ORDINARY_RELICS
            or any(v[32+2*size:112])):
        return None
    physical = tuple(range(RULES[name][1]))
    if name == "The Cleric":
        # Below 35 gold the original kernel still advertises Heal. Leave its source correction alone.
        if v[2] < 35:
            return None
        if v[2] < 75:
            physical = (0, 2)
    for i in range(64):
        expected = (8, i, 0, 0, 0, 1) if i in physical else (0,) * 6
        if v[322+6*i:328+6*i] != expected:
            return None
    if v[1769] not in (16, len(physical)):
        return None
    return name, physical


def quoted_result(name, v):
    hp, maximum, gold = v[:3]
    start = 2970 + 9*RULES[name][0]
    row = v[start:start+9]
    if name == "Big Fish" and row == (16,0,0,0,0,5,0,0,0):
        return hp+5, maximum+5, gold
    if name == "The Cleric" and row == (10,0,35,0,int(maximum)//4,0,0,0,0):
        return min(hp+row[4], maximum), maximum, gold-35
    if name == "World of Goop" and row == (2,0,row[2],0,0,0,0,0,0) and 0 <= row[2] <= gold:
        return hp, maximum, gold-row[2]
    return None


class EventResourcesMixin:
    def _capture(self, source):
        transition = self._transition
        out = super()._capture(source)
        if out.page == "DELEGATED":
            v = out.state.vector
            options = checked_options(v)
            if options:
                _, slots = options
                ids = tuple(i for i in range(110, 170) if out.supported_actions[i])
                if ids == tuple(range(110, 110+len(slots))):
                    vector = v[:1769] + (len(slots),) + v[1770:]
                    self._current = replace(out, state=replace(out.state, vector=vector))
                    return self._current
        if (out.page != "EVENT_RESULT_UNVERIFIED" or not self._event_pending
                or out.done or not transition):
            return out
        original, action, offer = transition
        if offer is None:
            return out
        v = offer.vector
        options = checked_options(v)
        if not options:
            return out
        name, slots = options
        expected_slot = RULES[name][0]
        if (offer.name != name or offer.physical != expected_slot or expected_slot not in slots
                or action != 81 + expected_slot):
            return out
        require(self._source_id == source.frame_id and source is self._delegate._current
                and original.engine_steps+1 == source.engine_steps == out.engine_steps,
                "Event response belongs to a different decision")
        w = source.state.vector
        if (quoted_result(name, v) != w[:3] or w[3:6] != v[3:6] or w[6:10] != (5,0,3,0)
                or w[10:26] != v[10:26] or w[32:322] != v[32:322] or w[706:1769] != v[706:1769]
                or w[1770:2683] != v[1770:2683] or w[2748:2968] != v[2748:2968]
                or w[3114:] != v[3114:]):
            return out
        public = list(v)
        public[:3] = w[:3]
        public[322:706] = [8,0,0,0,0,1] + [0]*378
        public[1769] = 1
        public[2683:2748] = [2] + [0]*64
        public[2968:3114] = [2,1] + [0]*144
        leave = tuple(i == 110 for i in range(189))
        empty_slots = v[16:22] == (2,0,0,0,0,0)
        self._current = replace(out, state=replace(out.state, vector=tuple(public)),
                                page="EVENT_RESULT", policy_mask=None,
                                supported_actions=leave,
                                action_gaps=(EMPTY_RESULT,) if empty_slots else ("event_result_full_mask_unverified",))
        return self._current


class ResourceSetup(EventResourcesMixin, IdolSetup):
    pass


class ResourceEngine(PolicyEngine):
    setup_class = ResourceSetup


class ResourceSession:
    def __init__(self, backing=None):
        if backing is not None and not isinstance(backing, PolicyEngine):
            raise TypeError("Expected a resource-event engine")
        if backing is not None and not issubclass(backing.setup_class, EventResourcesMixin):
            raise TypeError("Missing reviewed event source")
        self.delegate = base_session(backing if backing is not None else ResourceEngine())
        self._frame = None
        self._lock = RLock()

    def __getattr__(self, name):
        return getattr(self.delegate, name)

    def _publish(self, frame):
        state = replace(frame.state, state_version=frame.state.state_version+FEATURE)
        if EMPTY_RESULT in frame.action_gaps:
            v = state.vector
            require(frame.action_version == POLICY_VERSION and frame.page == "EVENT_RESULT"
                    and v[16:22] == (2,0,0,0,0,0) and v[2968:2970] == (2,1)
                    and v[1769] == 1 and frame.supported_actions == tuple(i==110 for i in range(ACTION_COUNT)),
                    "Incomplete empty-pocket event result")
            frame = replace(frame, policy_mask=frame.supported_actions,
                            action_gaps=tuple(g for g in frame.action_gaps if g != EMPTY_RESULT))
        self._frame = replace(frame,state=state)
        return self._frame

    def reset(self, seed, **kwargs):
        with self._lock:
            return self._publish(self.delegate.reset(seed, **kwargs))

    def reset_fixture(self, request):
        with self._lock:
            return self._publish(self.delegate.reset_fixture(request))

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            return self._publish(self.delegate.step(action_id,frame_id=frame_id,action_version=action_version))

    def real_action_mask(self, *, frame_id):
        with self._lock:
            if self._frame is None or frame_id != self._frame.frame_id:
                raise StaleFrameError("Expected the current event frame")
            actual = self.delegate.real_action_mask(frame_id=frame_id)
            defined = self._frame.policy_mask
            if actual is not None and defined is not None:
                require(defined == actual, "Upstream legality differs from resource-event controls")
            return defined if actual is None else actual


make_session = ResourceSession
