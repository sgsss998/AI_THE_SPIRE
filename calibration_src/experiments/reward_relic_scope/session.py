"""Keep ordinary reward actions conditional on the actual, reviewed relic layout."""
from dataclasses import replace

from experiments.policy_composed import ComposedPolicySession
from experiments.reward_ui_adapter.adapter import OVERVIEW, RewardSession, Unsupported, require
from experiments.reward_ui_adapter.model_env import RewardPolicySession
from silent_env.observation import schema

RELICS = schema()["enums"]["RelicId"]
NAMES = ("FUSION_HAMMER", "BLACK_STAR", "HOVERING_KITE", "SNECKO_SKULL", "COFFEE_DRIPPER",
         "NEOWS_LAMENT", "ICE_CREAM", "BIRD_FACED_URN", "KUNAI")
REVIEWED = frozenset(RELICS[n] for n in NAMES)
RING = RELICS["RING_OF_THE_SNAKE"]


def identity(packet):
    b = packet.base
    require(len(b) == 1761 and b[5:9] == (20,2,0,5) and b[3] > 0 and not packet.event,
            "Expected regular post-combat reward")
    count = len(packet.relic_ids)
    require(count in (1,2) and b[23] == count, "Expected a reviewed single item, optionally with Ring")
    wire = b[32:112:2]
    require(not any(wire[count:]) and all(n == int(n) and n > 0 for n in wire[:count]),
            "Invalid relic wire identity")
    ids = tuple(int(n)-1 for n in wire[:count])
    labels = tuple("Ring of the Snake" if n == RING else f"other:{n}" for n in ids)
    require(labels == packet.relic_ids and len(set(ids)) == count and
            len(set(ids) - {RING}) == 1 and set(ids) <= REVIEWED | {RING},
            "Unreviewed relic or inconsistent identities")
    return tuple(b[32:32+2*count])


class _OrdinaryRewardControls:
    """The frozen UI adapter validates reward rows against its no-relic baseline.

    This private adapter removes the separately verified nuisance fields only while
    validating those controls. The public state is restored from the same packet.
    """
    def __init__(self, provider):
        self.provider = provider
        self.baseline = identity(provider.peek())
        self.last = None

    def _raw(self, packet):
        signature = identity(packet)
        require(signature == self.baseline, "Relics changed during this reward")
        self.last = packet
        b = list(packet.base)
        b[23] = 0
        b[32:112] = [0] * 80
        return replace(packet, relic_ids=(), base=tuple(b))

    def peek(self):
        return self._raw(self.provider.peek())

    def step(self, aid):
        self.peek()
        packet = self.provider.step(aid)
        if packet.base[6] == 5 and not packet.base[7]:
            require(packet.base[23] == len(self.baseline)//2 and
                    packet.base[32:32+len(self.baseline)] == self.baseline, "Map receipt changed relics")
            return packet
        return self._raw(packet)


class ScopedRewardUI(RewardSession):
    def __init__(self, provider):
        self.checked = _OrdinaryRewardControls(provider)
        super().__init__(self.checked)

    def frame(self):
        with self._lock:
            frame = super().frame()
            actual = self.checked.last.base
            restored = list(frame.policy.base1761)
            restored[23] = actual[23]
            restored[32:112] = actual[32:112]
            return replace(frame, policy=replace(frame.policy, base1761=tuple(restored)))

    def step(self, action, *, token):
        result = super().step(action, token=token)
        return self.frame() if self._active else result


class RewardRelicScopeMixin:
    """Inject before the legacy reward layer; unrelated screens bypass this check."""
    def _capture(self, source):
        if (not source.done and source.state.vector[6] == OVERVIEW and self._reward is None):
            try:
                self._reward = ScopedRewardUI(self._provider)
            except Unsupported:
                pass
        return super()._capture(source)


class ScopedRewardPolicySession(RewardRelicScopeMixin, RewardPolicySession):
    def _state_version(self, source):
        return "silent-reward-reviewed-relics-v1+" + source.state.state_version


class ScopedComposedSession(RewardRelicScopeMixin, ComposedPolicySession):
    def _state_version(self, source):
        return "silent-reward-reviewed-relics-v1+" + super()._state_version(source)
