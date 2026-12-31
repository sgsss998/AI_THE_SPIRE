"""Keep physical player holdings visible while an original event outcome awaits review."""
from dataclasses import replace


def project(frame,engine):
    if frame.page != "EVENT_RESULT_UNVERIFIED" or frame.done:
        return frame
    owner=engine._inner.delegate
    source=owner._delegate._current
    packet=engine._raw
    if (not owner._event_pending or source is None or packet is None or owner._source_id!=source.frame_id
            or source.engine_steps!=frame.engine_steps or packet.engine_steps!=frame.engine_steps):
        raise ValueError("Unbound event outcome snapshot")
    world=source.state.vector
    physical=packet.raw_base
    regions=((0,6),(10,26),(32,112),(112,322),(706,898))
    if (world[6:10]!=(5,0,3,0) or any(world[i:j]!=physical[i:j] for i,j in regions)
            or world[3]!=engine._source._env.floor):
        raise ValueError("Player holdings belong to a different event outcome")
    values=list(frame.state.vector)
    for start,end in regions:
        values[start:end]=world[start:end]
    # The engine has already prepared the next map. Its choices are not event-result buttons.
    values[8]=world[8]
    values[1762:1764]=world[1762:1764]
    return replace(frame,state=replace(frame.state,vector=tuple(values)))
