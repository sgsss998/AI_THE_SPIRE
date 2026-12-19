"""R2 adds the ordinary Dash occurrence to verified campfire smithing, with isolated R1 methods."""
from functools import update_wrapper
from types import FunctionType

from experiments.combat_loot193 import session as loot
from experiments.common_relic193.rules import relic_id
from experiments.reward_ui_adapter.adapter import Unsupported, RewardSession
from experiments.permanent_grid193 import session as smith
from experiments.permanent_grid193.cancel import PermanentPreviewCancelMixin
from experiments.sa_calibration_round1.actions.chest_candidate import CandidateSession, FlexEngine, FlexSetup
from silent_env.silent_a20 import _base_session


def _local_dependencies(function, **replacements):
    """Reuse the published validator, including its closure and all checks, with private dependencies.

    The R1 module has fixed globals instead of parameters. Building a local function avoids
    mutating that module or affecting other R1 sessions in the same process.
    """
    namespace = dict(function.__globals__, **replacements)
    local = FunctionType(function.__code__, namespace, function.__name__,
                         function.__defaults__, function.__closure__)
    local.__kwdefaults__ = function.__kwdefaults__
    return update_wrapper(local, function)


_dash_positions = _local_dependencies(smith.positions, SINGLE_UPGRADE=smith.SINGLE_UPGRADE | {'Dash'})


def camp_positions(raw, frame, backend, actual):
    known = smith.positions(raw, frame, backend, actual)
    if known is not None or frame.state.vector[8:10] != (2, 0):
        return known
    if not any(backend.CARD_IDS[cid-1] == 'Dash' for cid, _ in smith.deck(frame.state.vector)):
        return None
    return _dash_positions(raw, frame, backend, actual)


class CampPreview(PermanentPreviewCancelMixin):
    """Validate cancellation against the same private occurrence map as selection."""
    step = _local_dependencies(PermanentPreviewCancelMixin.step, positions=camp_positions)


class CampUpgrade(smith.PermanentGridMixin):
    step = _local_dependencies(smith.PermanentGridMixin.step, positions=camp_positions)
    _verified_commit = _local_dependencies(smith.PermanentGridMixin._commit_upgrade, positions=camp_positions)

    def _commit_upgrade(self):
        chosen = self._upgrade
        added = chosen.origin == (7, 0) and any(
            self._source._backend.CARD_IDS[cid-1] == 'Dash' for cid, _ in smith.deck(chosen.base.state.vector))
        result = self._verified_commit()
        if added:
            # The native confirmation commits the upgrade. Its subsequent leave-only screen
            # changes no game state; the replay records that separate original acknowledgement.
            assert result.page == 'PERMANENT_UPGRADE_RESULT' and chosen.next_map.state.vector[6] == 5
            self._upgrade = None
            self._current = chosen.next_map
            return self._current
        return result


def courier_inventory(v):
    """The two archived static relics with their actual counters and potion belt."""
    if v[23] != 2 or tuple(v[32:36]) != (loot.RING,0,relic_id('THE_COURIER'),0) or any(v[36:112]):
        return None
    if tuple(v[16:22]) != (2, smith.schema()['enums']['Potion']['EXPLOSIVE_POTION']+1,0,0,0,0):
        return None
    return tuple(v[32:36])


_courier_victory = _local_dependencies(loot.ordinary, inventory=courier_inventory)


class CourierControls(loot.Controls):
    __init__ = _local_dependencies(loot.Controls.__init__, inventory=courier_inventory)
    _raw = _local_dependencies(loot.Controls._raw, inventory=courier_inventory)


class CourierReward(loot.Page):
    def __init__(self, provider):
        self.checked = CourierControls(provider)
        RewardSession.__init__(self, self.checked)


class FrontierSetup(FlexSetup):
    def _capture(self, source):
        if self._ordinary_run and self._reward is None and _courier_victory(self._prior, source):
            try:
                packet=self._provider.peek()
                rows=[packet.base[j] for j in range(322,706,6) if packet.base[j]]
                if rows==[4,1,1,1,6]:
                    self._reward=CourierReward(self._provider)
            except Unsupported:
                pass
        return super()._capture(source)


class FrontiersEngine(FlexEngine, CampPreview, CampUpgrade):
    """Retain upstream setup/sync and insert the two smithing checks at their original MRO positions."""
    setup_class = FrontierSetup


def make_engine():
    return FrontiersEngine()


def make_session(engine=None):
    backing = engine if engine is not None else make_engine()
    if not isinstance(backing, FrontiersEngine):
        raise TypeError('Expected an R2 campfire engine')
    return CandidateSession(_base_session(backing))
