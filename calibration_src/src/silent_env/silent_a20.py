"""The local policy-validation entry point for the Silent A20 simulator."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from experiments.natural_death_parity193.session import BUILD as DEATH_BUILD, PIN as DEATH_PIN, attach as bind_death_settlement
from experiments.ordinary_events193.session import EventSession
from experiments.ordinary_reward_inventory193.signature import signature as inventory_signature
from experiments.policy_backend_hand_order.candidate import PINNED_BUILD, PINNED_SHA
from experiments.reward_mask_parity193.session import RewardMaskSession
from experiments.shop_progress193 import ShopSession
from experiments.reward_discard193.session import DiscardEngine
from experiments.public_hand_fees.session import SUFFIX
from experiments.stolen_gold193.session import BUILD as GOLD_BUILD, PIN as GOLD_PIN, GoldEngine, GoldMaskSession
from experiments.combat_loot193.frozen import Frozen as ChoiceEngine
from experiments.combat_loot193.session import LootSetup, LootMaskSession
from experiments.golden_loot193.session import IdolSetup, IdolMaskSession
from experiments.match_play193.session import MatchMixin
from experiments.opening_outcomes193.session import VERSION as PAID_GOLD_VERSION
from experiments.retail_map_layout193.ending import EndingMapRoutesMixin
from experiments.permanent_grid193.session import VERSION as UPGRADE_VERSION
from experiments.reward_resolution193.mask import PaidCardsMaskSession
from experiments.visible_map_routes193.session import MapRoutesMixin
from silent_env.interface import InterfaceMismatch
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION
from silent_env.passive_boss_swap import finish as finish_passive_boss_swap

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / "experiments/ordinary_reward_inventory193/INTERFACE.json"
MANIFEST = ROOT / "contracts/silent_a20_interface.json"


class SilentA20Session(MapRoutesMixin, ShopSession):
    """A single game owns the map, store and combat state."""


class GoldPolicySession(SilentA20Session):
    def _tag(self, frame):
        result = super()._tag(frame)
        state = result.state
        version = state.state_version.removesuffix(SUFFIX) + "+targeted-gold-row-v1" + SUFFIX
        return replace(result, state=replace(state, state_version=version))


class TargetLootEngine(ChoiceEngine):
    """The ordinary-target and ordinary-loot checkpoint."""
    setup_class = LootSetup


class MatchEngine(MatchMixin, TargetLootEngine):
    """Frozen flip-board, poison settlement and ordinary loot release."""
    setup_class = IdolSetup


class PublicEventsEngine(MatchEngine):
    """Released event and passive starting-relic checkpoint."""
    def __init__(self):
        if self.setup_class is IdolSetup:
            from silent_env.resource_event_setup import CurrentEventSetup
            self.setup_class = CurrentEventSetup
        super().__init__()

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            prior = self._current
            frame = super().step(action_id, frame_id=frame_id, action_version=action_version)
            return finish_passive_boss_swap(self, prior, action_id, frame)


class PolicyEngine(PublicEventsEngine):
    """Silent A20 evaluation with ordinary postcombat rewards for the reviewed boss relics."""
    def __init__(self):
        if self.setup_class is IdolSetup:
            from experiments.reward_frontier_640.discard_candidate import WristRewardSetup
            self.setup_class = WristRewardSetup
        super().__init__()


class CurrentPolicySession(EndingMapRoutesMixin, GoldPolicySession):
    def _tag(self, frame):
        result = super()._tag(frame)
        state = result.state
        version = state.state_version.removesuffix(SUFFIX) + PAID_GOLD_VERSION + UPGRADE_VERSION + "+neow-paid-rare-cards-v1" + SUFFIX
        return replace(result, state=replace(state, state_version=version))


class MatchPolicySession(CurrentPolicySession):
    def _tag(self, frame):
        f = super()._tag(frame)
        version = f.state.state_version.removesuffix(SUFFIX) + "+visible-match-board-v1" + SUFFIX
        return replace(f, state=replace(f.state, state_version=version))


class CurrentLegalitySession(PaidCardsMaskSession):
    def real_action_mask(self, *, frame_id):
        with self._lock:
            legal = super().real_action_mask(frame_id=frame_id)
            complete = self._frame.policy_mask
            if legal is not None and complete is not None and tuple(legal) != tuple(complete):
                raise InterfaceMismatch("Public action sets disagree for the same decision")
            return legal if legal is not None else complete


class EventPolicySession(MatchPolicySession):
    def _tag(self, frame):
        f = super()._tag(frame)
        version = f.state.state_version.removesuffix(SUFFIX) + "+resource-events-shining-and-passive-boss-swap-v1" + SUFFIX
        return replace(f,state=replace(f.state,state_version=version))


class BossRewardPolicySession(EventPolicySession):
    def _tag(self, frame):
        result = super()._tag(frame)
        version = result.state.state_version.removesuffix(SUFFIX) + "+boss-combat-loot-and-wrist-discard-v1" + SUFFIX
        return replace(result,state=replace(result.state,state_version=version))


class EventLegalitySession(CurrentLegalitySession):
    def step(self, action_id, *, frame_id, action_version):
        from experiments.event_result_frontiers193.session import EMPTY_RESULT
        from silent_env.resource_event_setup import displayed_slots
        with self._lock:
            frame = super().step(action_id,frame_id=frame_id,action_version=action_version)
            if frame.page == "DELEGATED":
                v = frame.state.vector
                slots = displayed_slots(v)
                if slots:
                    choices = [i for i in (*range(110,170),*range(189,193)) if frame.supported_actions[i]]
                    if choices == list(range(110,110+len(slots))) and v[1769] != len(slots):
                        # The old verifier uses the raw vector's digest to bind its action mask.
                        # Supply the display count after that check so no previously verified mask is lost.
                        self._frame = replace(frame,state=replace(frame.state,vector=v[:1769]+(len(slots),)+v[1770:]))
            if EMPTY_RESULT in frame.action_gaps:
                v = frame.state.vector
                if (frame.page != "EVENT_RESULT" or frame.action_version != POLICY_VERSION
                        or v[16:22] != (2,0,0,0,0,0) or v[2968:2970] != (2,1) or v[1769] != 1
                        or frame.supported_actions != tuple(i == 110 for i in range(ACTION_COUNT))):
                    raise InterfaceMismatch("Resource-event result and its only public control differ")
                self._frame = replace(frame,policy_mask=frame.supported_actions,
                                      action_gaps=tuple(g for g in frame.action_gaps if g != EMPTY_RESULT))
            return self._frame


def make_engine():
    """Create the backend used by the current Silent A20 evaluator."""
    from experiments.compact_silent_a20.neow_treasure.session import ReviewedEngine
    return ReviewedEngine()


def make_session(backing=None):
    """Return one isolated evaluator. Explicit older backends keep their reviewed interface."""
    from experiments.compact_silent_a20.neow_treasure.session import ReviewedEngine, attach
    engine = make_engine() if backing is None else backing
    session = _base_session(engine)
    return attach(session) if isinstance(engine, ReviewedEngine) else session


def _base_session(engine):
    if type(engine) is DiscardEngine:
        return RewardMaskSession(bind_death_settlement(SilentA20Session(EventSession(engine))))
    if not isinstance(engine, GoldEngine):
        raise TypeError("Expected the matching Silent A20 backend")
    session_type = (BossRewardPolicySession if isinstance(engine, PolicyEngine) else
                    EventPolicySession if isinstance(engine, PublicEventsEngine) else
                    MatchPolicySession if isinstance(engine, MatchEngine) else
                    CurrentPolicySession if isinstance(engine, ChoiceEngine) else GoldPolicySession)
    session = session_type(EventSession(engine))
    settled = bind_death_settlement(session)
    if isinstance(engine, TargetLootEngine):
        from experiments.ordinary_targeting193.session import attach
        settled = attach(settled)
        if isinstance(engine, MatchEngine):
            from experiments.poison_death193.session import attach as attach_poison
            if isinstance(engine, PolicyEngine):
                from silent_env.boss_reward_mask import BossRewardMaskSession
                return EventLegalitySession(BossRewardMaskSession(attach_poison(settled)))
            facade = EventLegalitySession if isinstance(engine, PublicEventsEngine) else CurrentLegalitySession
            return facade(IdolMaskSession(attach_poison(settled)))
        return CurrentLegalitySession(LootMaskSession(settled))
    rewards = GoldMaskSession(settled)
    return CurrentLegalitySession(rewards) if isinstance(engine, ChoiceEngine) else rewards


def interface_signature():
    """Compute the contract from the exact code loaded by make_session()."""
    from experiments.death_frontier_review193.replay import BUILD as target_build, PIN as target_pin, observer
    from experiments.neow_reward_640.session import BUILD as curse_build, PIN as curse_pin, kernel
    parent = inventory_signature()
    parent.assert_matches(json.loads(PARENT.read_bytes()))
    files = (
        "experiments/visible_map_routes193/session.py",
        "experiments/shop_progress193/session.py",
        "experiments/opening_outcomes193/session.py",
        "experiments/permanent_grid193/session.py",
        "experiments/permanent_grid193/cancel.py",
        "experiments/reward_resolution193/mask.py",
        "experiments/reward_resolution193/session.py",
        "experiments/reward_resolution193/RETAIL_POOLS.json",
        "experiments/retail_map_layout193/ending.py",
        "experiments/reward_discard193/session.py",
        "experiments/reward_mask_parity193/session.py",
        "experiments/natural_death_parity193/session.py",
        "experiments/natural_death_parity193/queue.cpp",
        str(DEATH_BUILD.relative_to(ROOT)),
        str(GOLD_BUILD.relative_to(ROOT)),
        "experiments/stolen_gold193/session.py",
        "experiments/stolen_gold193/module.cpp",
        "experiments/combat_loot193/frozen.py",
        "experiments/combat_loot193/session.py",
        "experiments/golden_loot193/session.py",
        "experiments/match_play193/board.py",
        "experiments/match_play193/session.py",
        "experiments/poison_death193/session.py",
        "experiments/ordinary_targeting193/session.py",
        "experiments/death_frontier_review193/replay.py",
        "experiments/death_frontier_review193/queue.cpp",
        str(target_build.relative_to(ROOT)),
        "experiments/event_result_frontiers193/session.py",
        "experiments/neow_outcome_frontiers193/session.py",
        "experiments/shining_result_frontiers193/session.py",
        "src/silent_env/passive_boss_swap.py",
        "src/silent_env/resource_event_setup.py",
        "experiments/reward_frontier_640/session.py",
        "experiments/reward_frontier_640/discard_candidate.py",
        "experiments/compact_silent_a20/neow_treasure/session.py",
        "experiments/combined_neow_640/session.py",
        "experiments/neow_gold_removal_640/session.py",
        "experiments/neow_reward_640/session.py",
        "experiments/neow_reward_640/mask.py",
        "experiments/neow_reward_640/kernel.cpp",
        str(curse_build.relative_to(ROOT)),
        "experiments/treasure_reward_640/session.py",
        "src/silent_env/boss_reward_mask.py",
        "src/silent_env/silent_a20.py",
    )
    digests = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in files}

    if digests[str(DEATH_BUILD.relative_to(ROOT))] != DEATH_PIN:
        raise InterfaceMismatch("Unrecognized death settlement observer")

    if digests[str(GOLD_BUILD.relative_to(ROOT))] != GOLD_PIN:
        raise InterfaceMismatch("Unrecognized gold reward build")
    if digests[str(target_build.relative_to(ROOT))] != target_pin:
        raise InterfaceMismatch("Unrecognized ordinary death observer")
    observer()
    if digests[str(curse_build.relative_to(ROOT))] != curse_pin:
        raise InterfaceMismatch("Unrecognized curse-paid opening build")
    curse_receipt = json.loads(curse_build.read_bytes())
    loaded_kernel = Path(kernel().__file__).resolve()
    if (loaded_kernel != (curse_build.parent / curse_receipt["file"]).resolve()
            or sha256(loaded_kernel.read_bytes()).hexdigest() != curse_receipt["sha256"]):
        raise InterfaceMismatch("Loaded curse-paid opening differs from the reviewed binary")

    def combined(prior):
        payload = json.dumps({"parent": prior, "files": digests}, sort_keys=True).encode()
        return sha256(payload).hexdigest()

    engine = make_engine()
    frame = make_session(engine).reset(1)
    module = Path(engine._source._backend.__file__).resolve()
    receipt_bytes = PINNED_BUILD.read_bytes()
    receipt = json.loads(receipt_bytes)
    binary = receipt["modules"]["sts_env"]
    if (sha256(receipt_bytes).hexdigest() != PINNED_SHA
            or module != (PINNED_BUILD.parent / binary["file"]).resolve()
            or sha256(module.read_bytes()).hexdigest() != binary["sha256"]):
        raise InterfaceMismatch("Loaded policy engine differs from its reviewed build")
    parent.assert_model_dimensions(len(frame.state.vector), len(frame.supported_actions))
    return replace(parent, state_version=frame.state.state_version, backend_build_sha256=PINNED_SHA,
                   action_adapter_version=parent.action_adapter_version + "+shop-reward-discard-gold-and-death-settlement-v1+ending-route-paid-neow-permanent-upgrade-cancel-and-complete-card-masks-v2+ordinary-targets-and-victory-loot-v1+match-poison-and-idol-v1+resource-events-shining-and-passive-boss-swap-v1+boss-combat-loot-and-wrist-discard-v1+settled-neow-and-linked-chest-rewards-v1",
                   state_decoder_sha256=combined(parent.state_decoder_sha256),
                   action_source_sha256=combined(parent.action_source_sha256))
