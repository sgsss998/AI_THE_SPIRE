"""Policy-facing Silent A20 simulator. Frames currently support evaluation and audit."""
from dataclasses import replace

from experiments.ordinary_events193.session import EventSession
from experiments.ordinary_reward_inventory193.session import InventoryEngine, InventorySession
from experiments.public_hand_fees.session import SUFFIX
from silent_env.action193 import choice_action
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema

MAP_VERSION = "+visible-map-exits-v1"
WING_BOOTS = schema()["enums"]["RelicId"]["WING_BOOTS"] + 1
CHOICES = tuple(choice_action(i) for i in range(64))


def map_exits(frame):
    """Bind each visible route button to an ordinary edge in the player's current map."""
    v = frame.state.vector
    if (frame.page != "DELEGATED" or frame.done or v[4] not in (1, 2, 3)
            or v[5:8] != (20, 5, 0) or v[1761] != 2):
        return None
    x, y = v[10:12]
    if (x, y) != (-1, -1) and not (x in range(7) and y in range(14)):
        return None
    if WING_BOOTS in v[32:112:2]:
        return None  # Flying has additional destinations outside normal edges.
    x, y = int(x), int(y)
    if y == -1:
        # The first row's accessible nodes have an outgoing edge.
        destinations = {col for col in range(7) if v[113 + 2*col]}
    else:
        offset = 112 + 2 * (7*y + x)
        room, edges = v[offset:offset+2]
        if not room or edges not in range(1, 8):
            raise InterfaceMismatch("The current map node lacks public exits")
        destinations = {x + bit - 1 for bit in range(3) if int(edges) & (1 << bit)}
    if not destinations or not destinations.issubset(range(7)) or any(v[364:706]):
        raise InterfaceMismatch("Map exits fall outside the seven map columns")
    for col in range(7):
        offset = 322 + 6*col
        room = v[112 + 2 * (7*(y+1) + col)]
        if col in destinations:
            if not room or v[offset:offset+6] != (7, col, room, 0, 0, 1):
                raise InterfaceMismatch("A reachable node differs from its public choice")
        elif any(v[offset:offset+6]):
            raise InterfaceMismatch("A displayed choice has no matching map edge")
    columns = tuple(sorted(destinations))
    for mask in (frame.supported_actions, frame.policy_mask):
        if mask is not None and tuple(i for i in CHOICES if mask[i]) != CHOICES[:len(columns)]:
            raise InterfaceMismatch("Model buttons do not match the visible map routes")
    if v[1769] not in (7, len(columns)):
        raise InterfaceMismatch("Unrecognized number of public map choices")
    return columns


class MapRoutesMixin:
    def _tag(self, frame):
        frame = super()._tag(frame)
        columns = map_exits(frame) if self._normal else None
        state = frame.state
        values = state.vector
        if columns is not None:
            if self._columns is not None and self._columns != columns:
                raise InterfaceMismatch("Two public projections disagree on route order")
            self._columns = columns
            values = values[:1769] + (len(columns),) + values[1770:]
        if not state.state_version.endswith(SUFFIX):
            raise InterfaceMismatch("Expected the policy with visible hand costs")
        version = state.state_version.removesuffix(SUFFIX) + MAP_VERSION + SUFFIX
        return replace(frame, state=replace(state, vector=values, state_version=version))


class MapSession(MapRoutesMixin, InventorySession):
    pass


def make_session(backing=None):
    """Create an independent game. reset(seed) opens the Silent A20 session."""
    if backing is not None and not isinstance(backing, InventoryEngine):
        raise TypeError("Expected the matching Silent A20 simulator")
    return MapSession(EventSession(InventoryEngine() if backing is None else backing))
