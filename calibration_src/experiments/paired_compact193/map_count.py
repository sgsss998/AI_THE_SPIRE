"""Project the reachable node count for an ordinary unselected first map, retaining its x coordinates."""
from dataclasses import replace
from threading import RLock

from experiments.public_hand_fees.session import SUFFIX
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION, choice_action
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError

VERSION = '+opening-map-visible-choice-count-v1'
# The three archived openings have precisely these relic arrangements.
OPENINGS = {(126,), (101,), (126, 117)}


def previous_session(*, require_settlement=True):
    from experiments.compact_frontier193.session import CompactPolicySession
    from experiments.neow_talk_mask193 import CompactPolicySession as OpeningLegality
    return OpeningLegality(CompactPolicySession(require_settlement=require_settlement))


def opening_columns(frame):
    v = frame.state.vector
    if len(v) != 3118 or frame.action_version != POLICY_VERSION:
        raise InterfaceMismatch('Expected the S3118/A193 public frame')
    if (frame.done or frame.page != 'DELEGATED' or v[6] != 5 or v[3:6] != (0, 1, 20)
            or v[7] != 0 or v[10:12] != (-1, -1) or v[1761] != 2):
        return None
    if tuple(v[k] for k in range(32,112,2) if v[k]) not in OPENINGS:
        return None
    if int(v[23]) != sum(bool(v[k]) for k in range(32,112,2)):
        raise InterfaceMismatch('Map and relic inventory disagree')
    if any(v[364:706]):
        raise InterfaceMismatch('Unexpected public choices on first-floor map')
    xs = []
    for x in range(7):
        room, edges = v[112+2*x:114+2*x]
        row = v[322+6*x:328+6*x]
        if (room, edges) == (0, 0):
            if any(row):
                raise InterfaceMismatch('A displayed map route has no starting node')
            continue
        if (room != 5 or edges != int(edges) or not 0 < edges <= 7
                or (x == 0 and int(edges) & 1) or (x == 6 and int(edges) & 4)
                or row != (7, x, room, 0, 0, 1)):
            raise InterfaceMismatch('Starting node and public choice row disagree')
        # Follow each indicated edge to an existing room on the following public map row.
        for bit, destination in enumerate((x-1,x,x+1)):
            if int(edges) & (1 << bit) and v[112+2*(7+destination)] <= 0:
                raise InterfaceMismatch('Public edge leads to an absent room')
        xs.append(x)
    if not xs or v[1769] not in (7,len(xs)):
        raise InterfaceMismatch('Unrecognized first-map count')
    # Other semantic actions, e.g. potions, have no bearing on the route count.
    dense = {choice_action(i) for i in range(len(xs))}
    domain = {choice_action(i) for i in range(64)}
    for mask in (frame.supported_actions, frame.policy_mask):
        if mask is not None and (len(mask) != ACTION_COUNT or {i for i in domain if mask[i]} != dense):
            raise InterfaceMismatch('Public route buttons do not use dense A193 indices')
    return tuple(xs)


class MapCountSession:
    def __init__(self, delegate=None):
        self.delegate = previous_session() if delegate is None else delegate
        self._lock = RLock()
        self._bound = self._current = self._columns = None
        self._normal = False

    def _publish(self, frame):
        self._bound = self._current = self._columns = None
        version = frame.state.state_version
        if not version.endswith(SUFFIX) or VERSION in version:
            raise InterfaceMismatch('Unexpected hand/state version for map-count projection')
        columns = opening_columns(frame) if self._normal else None
        values = frame.state.vector
        if columns is not None:
            values = values[:1769] + (len(columns),) + values[1770:]
        state = replace(frame.state, vector=values, state_version=version.removesuffix(SUFFIX)+VERSION+SUFFIX)
        self._bound = frame
        self._current = replace(frame, state=state)
        self._columns = columns
        return self._current

    def reset(self, seed, *, ascension=20, final_act=True):
        with self._lock:
            self._bound = self._current = self._columns = None
            self._normal = ascension == 20 and final_act is True
            return self._publish(self.delegate.reset(seed, ascension=ascension, final_act=final_act))

    def reset_fixture(self, request):
        with self._lock:
            self._bound = self._current = self._columns = None
            self._normal = False
            return self._publish(self.delegate.reset_fixture(request))

    def _check(self, frame_id):
        if self._current is None or frame_id != self._current.frame_id:
            raise StaleFrameError('Expected the latest map-count frame')

    def route_columns(self, *, frame_id):
        with self._lock:
            self._check(frame_id)
            return self._columns

    def real_action_mask(self, *, frame_id):
        with self._lock:
            self._check(frame_id)
            read = getattr(self.delegate, 'real_action_mask', None)
            return read(frame_id=self._bound.frame_id) if read is not None else None

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            self._check(frame_id)
            return self._publish(self.delegate.step(action_id, frame_id=self._bound.frame_id, action_version=action_version))
