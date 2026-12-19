"""Bind a passive boss-relic swap to the game that actually replaced the Silent's starting relic."""
from dataclasses import replace

from experiments.neow_outcome_frontiers193.session import result
from experiments.neow_talk_mask193.session import project
from experiments.policy_neow_cards.session import page, require
from silent_env.action193 import POLICY_VERSION


def finish(engine, prior, action, current):
    if (prior is None or prior.page != "NEOW_OFFERS" or action != 113 or prior.engine_steps != 0
            or current.page != "NEOW_RESULT_UNVERIFIED"):
        return current
    _, proof = project(prior, "NEOW_OFFERS")
    if proof is None or not proof.game_legal_mask[action]:
        return current
    source = engine._legacy._source
    shown_values = result(prior.state.vector, source.state.vector)
    if shown_values is None:
        return current
    raw = engine._raw
    require(engine._current is current and engine._source._current is raw
            and engine._legacy._current is engine._bound and source is engine._inner._current
            and raw.state.vector == source.state.vector
            and raw.packet_sha256 == raw.choice_metadata["packet_sha256"] and len(raw.packet_sha256) == 64
            and source.page == "DELEGATED" and not source.done and not current.done
            and source.engine_steps == current.engine_steps == raw.engine_steps == engine._source._env.steps == 1
            and prior.action_version == current.action_version == POLICY_VERSION, "Unbound passive relic swap")
    leave = page(source, "NEOW_RESULT", shown_values, {110})
    legacy = engine._legacy
    qualified = engine._sync(legacy._cost_projection(legacy._version(leave)), None)
    engine._current = replace(qualified, policy_mask=qualified.supported_actions, action_gaps=())
    return engine._current
