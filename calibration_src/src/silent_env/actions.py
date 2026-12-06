"""Partial, frame-local A189 <-> sts_lightspeed A146 semantic adapter.

This module neither drives a game nor computes its legal actions. The caller
supplies the current simulator mask and explicit semantic candidates from both
interfaces. Entity IDs must use the same registry; names are not identities.
Control steps with different state boundaries are not converted into macros.
"""

from dataclasses import dataclass
from numbers import Integral
from typing import Optional, Tuple, Union


A189_SIZE = 189
SIM_SIZE = 146
A189_VERSION = "communicationmod-189-v3"
SIM_COMMIT = "482b3ef29c93746ada7d6fd0fd16885d7cc30b1f"
ADAPTER_VERSION = "silent-action-adapter-v1"
EntityId = Union[int, str]


class ActionMappingError(ValueError):
    """The requested mapping cannot be established from the supplied frame."""


class InvalidContext(ActionMappingError):
    """Malformed, ambiguous, or inconsistent frame metadata."""


class UnrepresentableAction(ActionMappingError):
    """There is no supported one-step semantic mapping."""


class UnrepresentableState(ActionMappingError):
    """A layout capacity is exceeded; no truncation is performed."""


class IllegalGameAction(ActionMappingError):
    """The action is absent/invalid or the supplied game mask forbids it."""


def _int(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise InvalidContext(f"{name} must be an integer")
    value = int(value)
    if not low <= value <= high:
        raise InvalidContext(f"{name} outside {low}..{high}: {value}")
    return value


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise InvalidContext(f"{name} must be a nonempty string")


def _tuple(value, name):
    if not isinstance(value, (tuple, list)):
        raise InvalidContext(f"{name} must be a tuple/list")
    return tuple(value)


@dataclass(frozen=True)
class ChoiceCandidate:
    """One current choice, with a cross-interface semantic identity.

    slot is local to this list, never part of the matching key. object_key
    identifies the occurrence (including reward group/shop position/instance),
    so two copies of one card retain distinct identities. operation is explicit:
    e.g. 'select', 'unselect', 'acquire', 'open_reward', 'replace_selection'.
    'open_reward' and 'acquire' intentionally cannot match. Raw entity IDs are
    preserved, including relics; this module applies no policy exclusion.
    """

    slot: int
    entity_type: str
    entity_id: EntityId
    object_key: str
    operation: str

    def __post_init__(self):
        _int(self.slot, "choice slot", 0, 63)
        for name in ("entity_type", "object_key", "operation"):
            _text(getattr(self, name), name)
        if isinstance(self.entity_id, bool) or not isinstance(self.entity_id, (int, str)):
            raise InvalidContext("entity_id must be an explicit integer/string registry ID")
        if isinstance(self.entity_id, str):
            _text(self.entity_id, "entity_id")
        elif self.entity_id < 0:
            raise InvalidContext("entity_id must not be negative")

    @property
    def semantic_key(self):
        return self.operation, self.entity_type, self.entity_id, self.object_key

    @property
    def object_identity(self):
        return self.entity_type, self.entity_id, self.object_key


@dataclass(frozen=True)
class ControlBinding:
    """An explicitly equivalent proceed/skip/leave choice in THIS sim frame."""

    a189_id: int
    sim_choice: ChoiceCandidate

    def __post_init__(self):
        _int(self.a189_id, "control action", 0, 188)
        operations = {171: "proceed", 177: "skip", 178: "leave"}
        if self.a189_id not in operations or not isinstance(self.sim_choice, ChoiceCandidate):
            raise InvalidContext("control binding supports explicit proceed/skip/leave only")
        if self.sim_choice.operation != operations[self.a189_id]:
            raise InvalidContext("control operation disagrees with its A189 ID")


def _candidates(value, name, limit, *, dense):
    result = _tuple(value, name)
    if len(result) > limit:
        raise UnrepresentableState(f"{name} has {len(result)} candidates; maximum {limit}")
    if any(not isinstance(c, ChoiceCandidate) for c in result):
        raise InvalidContext(f"{name} must contain ChoiceCandidate values")
    slots = [c.slot for c in result]
    if len(set(slots)) != len(slots):
        raise InvalidContext(f"{name} repeats a slot")
    if dense and slots != list(range(len(result))):
        raise InvalidContext(f"{name} must preserve the current dense list order")
    identities = [c.object_identity for c in result]
    if len(set(identities)) != len(identities):
        raise InvalidContext(f"{name} repeats an object occurrence")
    return result


@dataclass(frozen=True)
class ActionContext:
    """Immutable, caller-supplied metadata for ONE synchronized decision frame.

    Requires-target comes from the simulator's actual target predicate, not a
    potion's thrown/animation flag. Empty potion slots are None and retained.
    monster_count includes dead/untargetable original slots; game_mask carries
    their actual legality. No filtering or slot compression is allowed.

    a189_choices is the current visible list; a189_selected is current selected
    order. sim_choices uses the original simulator candidate slots. HAND toggle
    candidates use operation='select' or 'unselect' according to current state.
    No freshness, engine-equivalence, or candidate-extraction proof is implied.
    """

    screen: str
    game_mask: Tuple[bool, ...]
    hand_requires_target: Tuple[bool, ...] = ()
    potion_requires_target: Tuple[Optional[bool], ...] = ()
    monster_count: int = 0
    a189_choices: Tuple[ChoiceCandidate, ...] = ()
    sim_choices: Tuple[ChoiceCandidate, ...] = ()
    a189_selected: Tuple[ChoiceCandidate, ...] = ()
    selection_mode: str = "single"
    hand_confirm_equivalent: bool = False
    controls: Tuple[ControlBinding, ...] = ()

    def __post_init__(self):
        _text(self.screen, "screen")
        if self.selection_mode not in ("single", "toggle"):
            raise InvalidContext("selection_mode must be single or toggle")
        if type(self.hand_confirm_equivalent) is not bool:
            raise InvalidContext("hand_confirm_equivalent must be an explicit boolean")
        if self.hand_confirm_equivalent and (self.screen != "HAND_SELECT" or self.selection_mode != "toggle"):
            raise InvalidContext("confirm equivalence is limited to explicit HAND multi-select")
        mask = _tuple(self.game_mask, "game_mask")
        if len(mask) != SIM_SIZE:
            raise InvalidContext("game_mask must have exactly 146 entries")
        if any(not isinstance(x, Integral) or x not in (0, 1) for x in mask):
            raise InvalidContext("game_mask entries must be boolean or integer 0/1")
        object.__setattr__(self, "game_mask", tuple(bool(x) for x in mask))
        for name, limit in (("hand_requires_target", 10), ("potion_requires_target", 5)):
            values = _tuple(getattr(self, name), name)
            if len(values) > limit:
                raise UnrepresentableState(f"{name} exceeds {limit} original slots")
            if any(type(x) is not bool and not (name == "potion_requires_target" and x is None) for x in values):
                raise InvalidContext(f"{name} needs exact target booleans (None only for empty potion slots)")
            object.__setattr__(self, name, values)
        _int(self.monster_count, "monster_count", 0, 6)
        if self.monster_count > 5:
            raise UnrepresentableState("A146 has only five original monster target slots")
        for name, limit, dense in (("a189_choices", 60, True), ("sim_choices", 60, False),
                                   ("a189_selected", 10, True)):
            object.__setattr__(self, name, _candidates(getattr(self, name), name, limit, dense=dense))
        controls = _tuple(self.controls, "controls")
        if any(not isinstance(c, ControlBinding) for c in controls):
            raise InvalidContext("controls must contain ControlBinding values")
        if len({c.a189_id for c in controls}) != len(controls):
            raise InvalidContext("duplicate control action")
        if any(c.sim_choice not in self.sim_choices for c in controls):
            raise InvalidContext("control target must be an exact current sim candidate")
        visible_keys = {c.semantic_key for c in self.a189_choices}
        if any(c.sim_choice.semantic_key in visible_keys for c in controls):
            raise InvalidContext("a sim choice cannot alias an A189 choice and a control")
        object.__setattr__(self, "controls", controls)
        # More than 60 semantic candidates is a state error, even when some are
        # illegal now. Do not disguise a capacity loss as a game mask of False.
        if self.a189_selected:
            if self.screen != "HAND_SELECT" or self.selection_mode != "toggle":
                raise UnrepresentableState("selected-slot unchoose is supported only in explicit HAND toggle context")
            if any(c.operation != "unselect" for c in self.a189_selected):
                raise InvalidContext("selected candidates must explicitly represent unselect")
        if self.screen == "HAND_SELECT" and any(c.operation not in ("select", "replace_selection") for c in self.a189_choices):
            raise InvalidContext("HAND visible candidates must select or explicitly request replacement")
        if self.screen == "HAND_SELECT" and self.selection_mode == "toggle":
            visible = {c.object_identity for c in self.a189_choices}
            if visible.intersection(c.object_identity for c in self.a189_selected):
                raise InvalidContext("a HAND object cannot be both remaining and selected")
            if any(c.operation not in ("select", "unselect") for c in self.sim_choices):
                raise InvalidContext("HAND toggle simulator candidates must explicitly select/unselect")


def _context(context):
    if not isinstance(context, ActionContext):
        raise InvalidContext("an ActionContext is required")


def _candidate_at(candidates, slot, side):
    for candidate in candidates:
        if candidate.slot == slot:
            return candidate
    raise UnrepresentableAction(f"{side} candidate {slot} has no semantic binding")


def _match(candidate, candidates, side):
    matches = [c for c in candidates if c.semantic_key == candidate.semantic_key]
    if len(matches) != 1:
        raise UnrepresentableAction(f"{side} has {len(matches)} exact semantic matches for {candidate.semantic_key!r}")
    return matches[0]


def _target_flag(values, slot, kind):
    if slot >= len(values) or values[slot] is None:
        raise IllegalGameAction(f"absent {kind} original slot {slot}")
    return values[slot]


def _checked_sim(action_id, context):
    if not context.game_mask[action_id]:
        raise IllegalGameAction(f"sim game mask rejects action {action_id}")
    return action_id


def _a_target_to_sim(encoded_target, requires_target, context):
    if not requires_target:
        if encoded_target != 0:
            raise IllegalGameAction("untargeted action must use its explicit A189 no-target slot")
        return 0
    if encoded_target == 0:
        raise IllegalGameAction("targeted action is missing its original monster slot")
    original = encoded_target - 1
    if original >= 5:
        raise UnrepresentableAction("A189 monster slot 5 has no A146 target position")
    if original >= context.monster_count:
        raise IllegalGameAction("target is outside the current original monster array")
    return original


def _sim_target_to_a(target, requires_target, context):
    if not requires_target:
        if target != 0:
            raise IllegalGameAction("sim nonzero target position is invalid for an untargeted action")
        return 0
    if target >= context.monster_count:
        raise IllegalGameAction("target is outside the current original monster array")
    return target + 1


def a189_to_sim(action_id: int, context: ActionContext) -> int:
    """Convert one representable action and require the supplied game mask."""
    _context(context)
    action_id = _int(action_id, "A189 action", 0, A189_SIZE - 1)
    if action_id < 70:
        target, slot = divmod(action_id, 10)
        target = _a_target_to_sim(target, _target_flag(context.hand_requires_target, slot, "hand"), context)
        result = 5 * slot + target
    elif action_id < 105:
        if action_id < 75:
            slot, target = action_id - 70, 0
        else:
            target, slot = divmod(action_id - 75, 5)
            target += 1
        target = _a_target_to_sim(target, _target_flag(context.potion_requires_target, slot, "potion"), context)
        result = 50 + 5 * slot + target
    elif action_id < 110:
        slot = action_id - 105
        _target_flag(context.potion_requires_target, slot, "potion")
        result = 75 + slot
    elif action_id < 170:
        source = _candidate_at(context.a189_choices, action_id - 110, "A189")
        result = 81 + _match(source, context.sim_choices, "sim").slot
    elif action_id == 170:
        result = 80
    elif action_id == 172:
        if not context.hand_confirm_equivalent:
            raise UnrepresentableAction("confirm requires explicitly equivalent HAND multi-select commit boundaries")
        result = 145
    elif action_id in (171, 177, 178):
        matches = [c for c in context.controls if c.a189_id == action_id]
        if not matches:
            raise UnrepresentableAction("control has no explicit equivalent current sim choice")
        result = 81 + matches[0].sim_choice.slot
    elif action_id >= 179:
        if context.screen != "HAND_SELECT" or context.selection_mode != "toggle":
            raise UnrepresentableAction("unchoose requires explicit HAND toggle semantics, not a global ID translation")
        source = _candidate_at(context.a189_selected, action_id - 179, "A189 selected")
        result = 81 + _match(source, context.sim_choices, "sim").slot
    elif action_id in (174, 175):
        raise UnrepresentableAction("A189 key/click slots are reserved and never policy actions")
    else:
        raise UnrepresentableAction("cancel/return have no implemented one-step mapping")
    return _checked_sim(result, context)


def sim_to_a189(action_id: int, context: ActionContext) -> int:
    """Convert one legal sim action; never silently drop an unmappable bit."""
    _context(context)
    action_id = _int(action_id, "sim action", 0, SIM_SIZE - 1)
    _checked_sim(action_id, context)
    if action_id < 50:
        slot, target = divmod(action_id, 5)
        target = _sim_target_to_a(target, _target_flag(context.hand_requires_target, slot, "hand"), context)
        return slot + 10 * target
    if action_id < 75:
        slot, target = divmod(action_id - 50, 5)
        target = _sim_target_to_a(target, _target_flag(context.potion_requires_target, slot, "potion"), context)
        return 70 + slot if target == 0 else 75 + slot + 5 * (target - 1)
    if action_id < 80:
        slot = action_id - 75
        _target_flag(context.potion_requires_target, slot, "potion")
        return 105 + slot
    if action_id == 80:
        return 170
    if action_id == 145:
        if not context.hand_confirm_equivalent:
            raise UnrepresentableAction("sim confirm lacks an explicitly equivalent HAND commit boundary")
        return 172
    source = _candidate_at(context.sim_choices, action_id - 81, "sim")
    for control in context.controls:
        if control.sim_choice == source:
            return control.a189_id
    if source.operation == "unselect" and context.screen == "HAND_SELECT":
        if context.selection_mode != "toggle":
            raise UnrepresentableAction("HAND unselect lacks explicit toggle semantics")
        return 179 + _match(source, context.a189_selected, "A189 selected").slot
    return 110 + _match(source, context.a189_choices, "A189").slot


def project_game_mask_to_a189(context: ActionContext) -> Tuple[bool, ...]:
    """Strict representability projection, NOT a new game legality oracle.

    Any legal sim action without a mapping raises. This cannot manufacture a
    partial all-clear mask by filtering unknown actions or policy exclusions.
    Source game_mask remains intact; reserved A189 positions remain false.
    """
    _context(context)
    result = [False] * A189_SIZE
    for sim_id, legal in enumerate(context.game_mask):
        if legal:
            action_id = sim_to_a189(sim_id, context)
            if result[action_id]:
                raise InvalidContext("multiple legal sim actions alias one A189 action")
            result[action_id] = True
    return tuple(result)
