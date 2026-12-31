"""Let a living combat decision complete Setup when another monster is already dead."""
from dataclasses import replace

from experiments.policy_setup_confirmation.session import setup_layout
from silent_env.interface import InterfaceMismatch
from ..death_family import session as ordinary
from ..fungi.session import checked_corpses


def controls(engine,frame,raw):
    if frame.page!="SETUP_HAND" or raw is not engine._source._current or raw is not engine._raw:
        return None
    v=frame.state.vector
    if frame.engine_steps!=raw.engine_steps or v[5:8]!=(20,9,1) or v[26:28]!=(19,1) or setup_layout(raw) is None:
        return None
    stack=engine._inner.delegate
    layout=stack._layout
    orig=tuple(range(len(raw.choice_metadata["choices"])))
    if (stack._backend is not engine._source or stack._source_id!=raw.frame_id or layout is None or len(layout.selected)>1
            or tuple(sorted(layout.remaining+layout.selected))!=orig or v[28]!=len(layout.selected)
            or v[2684:2684+len(orig)]!=layout.ranks()):
        return None
    ops={(b.policy_id,b.simulator_id,b.choice_row,b.operation) for b in raw.bindings}
    if ops!={(110+j,81+j,j,"setup_private_commit") for j in orig}:
        return None
    for j in orig:
        selected=int(j in layout.selected)
        if not engine._source._env.is_valid(81+j) or (v[325+6*j],v[1258+6*j])!=(selected,selected):
            return None
    ids=set(range(110,110+len(layout.remaining)))
    if layout.selected:ids.update((172,179))
    return ids if ids=={i for i,b in enumerate(frame.supported_actions) if b} else None


def attach(owner):
    node=owner
    while not isinstance(node,ordinary.r3.TransitionSession):
        node=vars(node).get("delegate",vars(node).get("base"))
        if node is None:raise InterfaceMismatch("Expected the combat settlement owner")
    pages=node.pages
    if node._frame is not None or getattr(pages,"_setup_edges_attached",False):
        raise InterfaceMismatch("Install once before the first episode")
    previous=pages._publish
    def publish(frame):
        last=pages._source
        result=previous(frame)
        if (pages.phase!=ordinary.r3.phase.UNKNOWN or not last or last.done or frame.done
                or last.state.vector[3:6]!=frame.state.vector[3:6] or last.page not in ("DELEGATED","SETUP_HAND")
                or frame.page not in ("DELEGATED","SETUP_HAND") or frame.page==last.page=="DELEGATED"):
            return result
        e=pages._backing;core=e._source._env;raw=e._raw
        if (raw is None or raw is not e._source._current or raw.engine_steps!=frame.engine_steps or
                raw.raw_base[993:1253]!=frame.state.vector[993:1253] or pages._source is not frame):
            return result
        witness=ordinary.r3.ordinary.observer().inspect(core)
        separated=ordinary.casualties(frame,witness)
        if separated is None:
            fungi=checked_corpses(witness,frame)
            if not fungi:return result
            separated=(fungi,())
        dead,escaped=separated
        if frame.page=="SETUP_HAND":
            if witness["input"]!=2 or not controls(e,frame,raw):return result
            full=not any(frame.state.vector[17:22])
            gaps=() if full else ("setup_potion_controls_unverified",)
        else:
            if (witness["input"]!=1 or witness["queue"] or frame.action_gaps or frame.policy_mask!=frame.supported_actions or
                    not ordinary.checked_bindings(frame,raw,core,set(dead)|set(escaped),False)):
                return result
            full=True;gaps=()
        values=list(result.state.vector)
        for j in dead:
            offset=993+52*j
            if frame.state.vector[offset:offset+3]==last.state.vector[offset:offset+3]:
                values[offset+10:offset+52]=[0]*42
        pages.phase=ordinary.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),
                               supported_actions=frame.supported_actions,policy_mask=frame.supported_actions if full else None,
                               action_gaps=gaps)
        return pages._current
    pages._setup_edges_attached=True
    pages._publish=publish
    return owner
