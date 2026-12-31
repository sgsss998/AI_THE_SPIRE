"""Install the reviewed reward scope on a new, single-engine combined session."""
from experiments.policy_grid_integration import GridPolicySession
from experiments.policy_neow_gold.session import CompactPolicySession as GoldSession
from experiments.policy_setup_confirmation.session import SetupPolicySession
from .session import RewardRelicScopeMixin, ScopedComposedSession


class ScopedGridPolicySession(GridPolicySession):
    def __init__(self):
        super().__init__()
        self.delegate = ScopedComposedSession(delegate=self._core)


class _ScopedSetup(RewardRelicScopeMixin, SetupPolicySession):
    pass


class CompactPolicySession(GoldSession):
    def __init__(self):
        super().__init__()
        inner = self._delegate
        inner.delegate = _ScopedSetup(core=inner._core)
        self._version_name = "silent-compact-ordinary-reward-relics-v6"
