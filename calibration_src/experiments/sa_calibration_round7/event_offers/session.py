"""Check the full original event menu, physical option rows and each outside-combat potion slot."""
from dataclasses import replace
from experiments.public_event_values.projection import IDS
from ..event_results import session as event
from ..shop_range import session as pot

EVENTS={IDS[n]+1:n for n in ("The Cleric","World of Goop","Shining Light")}
ROWSIZE=9


def slots(v,name):
    if name=="World of Goop":
        return (0,1)
    if name=="The Cleric":
        return tuple(j for j,cost in enumerate((35,75,0)) if v[2]>=cost)
    deck=event.deck(v)
    if any(n==0 and event.TYPES[str(card-1)] in ("ATTACK","SKILL","POWER") for card,n in deck):
        return (0,1)
    return None


def quotes(v,name):
    if name=="World of Goop":
        money=v[2981]
        return (v[2970:2979]==(5,11,0,75,0,0,0,0,0)
            and v[2979:2988]==(2,0,money,0,0,0,0,0,0) and 0<=money<=v[2])
    if name=="The Cleric":
        cost,remove=v[2970:2979],v[2979:2988]
        return ((cost==(10,0,35,0,int(v[1])//4,0,0,0,0) if v[2]>=35 else not any(cost))
            and (remove==(130,0,75,0,0,0,0,0,1) if v[2]>=75 else not any(remove))
            and not any(v[2988:2997]))
    return (v[2970:2979]==(129,int(v[1]*.3+.5),0,0,0,0,0,0,2)
        and not any(v[2979:2988]))


def expected(frame,engine):
    v=frame.state.vector
    name=EVENTS.get(v[9])
    if (frame.done or frame.page!="DELEGATED" or not name or v[4:9]!=(1,20,1,0,3)
            or v[2968:2970]!=(2,0) or not quotes(v,name)):
        return None
    raw=engine._source._current
    upstream=engine._inner._current
    if (engine._raw is not raw or raw.engine_steps!=frame.engine_steps or not upstream or upstream.engine_steps!=frame.engine_steps
            or upstream.page!=frame.page or upstream.policy_mask is None or upstream.action_gaps
            or upstream.state.vector[:26]!=v[:26] or upstream.state.vector[2968:3114]!=v[2968:3114]):
        return None
    allowed=slots(v,name)
    info=raw.choice_metadata["selection"].get("reviewed_public_event")
    if not allowed or info is None or info["phase"]!=0 or info["event_id"]!=IDS[name] or tuple(info["choice_slots"])!=allowed:
        return None
    physical=[r for r in raw.choice_metadata["choices"] if r["described"] and r["legal"]]
    if tuple(r["slot"] for r in physical)!=allowed or any(r["source_ref"]["container"]!="displayed_event_options" for r in physical):
        return None
    actual=tuple((b.policy_id,b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=="choose_event_option")
    options=tuple((110+j,row,81+row) for j,row in enumerate(allowed))
    if actual!=options or not all(raw.backend_mask[wire] and engine._source._env.is_valid(wire) for _,_,wire in options):
        return None
    controls={a for a,_,_ in options}
    for i,item in enumerate(v[17:17+int(v[16])]):
        if not item:continue
        if item not in pot.POTION_IDS:return None
        controls.add(105+i)
        if item in pot.OUTSIDE:controls.add(70+i)
    upstream_controls={i for i,b in enumerate(upstream.supported_actions) if b}
    raw_controls={b.policy_id for b in raw.bindings}
    if controls!=upstream_controls or controls!=raw_controls or int(v[1769])!=len(allowed):
        return None
    return controls


def project(frame,engine):
    if frame.action_gaps or frame.policy_mask is not None or frame.page!="DELEGATED":
        return frame
    controls=expected(frame,engine)
    if controls is not None and controls=={i for i,b in enumerate(frame.supported_actions) if b}:
        return replace(frame,policy_mask=frame.supported_actions)
    return frame
