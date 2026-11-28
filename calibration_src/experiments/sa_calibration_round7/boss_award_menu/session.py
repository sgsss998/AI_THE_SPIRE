"""Certify the full boss award from the live original-order reward rows and public purchase controls."""
from dataclasses import replace
from ..reward_family.card_bundles import BossAward
from ..reward_options.projection import valid


def project(frame,engine):
    if (frame.page not in ("CARD_REWARD","COMBAT_REWARD") or frame.action_gaps!=("native_reward_legal_oracle_partial",)
            or frame.state.vector[8]!=7 or frame.state.vector[4] not in (1,2)):return frame
    owner=engine._inner.delegate._reward
    if type(owner) is not BossAward or not valid(frame,owner):return frame
    raw=engine._source._current
    if (raw is not engine._raw or raw.engine_steps!=frame.engine_steps or raw.packet_sha256!=raw.choice_metadata["packet_sha256"]
            or raw.raw_base!=owner.p.base or raw.raw_base[6:10]!=(2,0,7,0)):return frame
    env=engine._source._env
    for op,physical in owner._actions.values():
        if physical is not None and (not raw.backend_mask[physical] or not env.is_valid(physical)):return frame
        if physical is None and op not in ("open","back"):return frame
    return replace(frame,policy_mask=frame.supported_actions,action_gaps=())
