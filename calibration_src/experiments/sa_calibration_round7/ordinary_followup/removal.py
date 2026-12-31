"""Certify Neow's final leave button using the exact physical removal and held map."""
from dataclasses import replace
from experiments.grid_sources193.session import NEOW


def project(frame, engine):
    if frame.page != "REMOVE_LEAVE" or frame.action_gaps != ("other_inputs_not_independently_enumerated",):
        return frame
    result = getattr(engine, "_removal", None)
    if result is None or result.kind not in ("neow", "cage") or len(set(result.selected)) != 2:
        return frame
    v = frame.state.vector
    if (v[3:10] != (0,1,20,1,0,10,NEOW) or any(v[17:22]) or v[1769] != 1
            or v[322:328] != (8,0,0,0,0,1) or any(v[328:706])
            or [i for i, enabled in enumerate(frame.supported_actions) if enabled] != [110]):
        return frame
    held = result.final_map
    if (held is None or held.done or engine._raw is not result.final_source
            or engine._raw is not engine._source._current or frame.engine_steps != held.engine_steps
            or held.state.vector[6] != 5 or v[:6] != held.state.vector[:6]
            or v[16:26] != held.state.vector[16:26] or v[32:112] != held.state.vector[32:112]
            or v[706:898] != held.state.vector[706:898]):
        return frame
    return replace(frame, policy_mask=frame.supported_actions, action_gaps=())
