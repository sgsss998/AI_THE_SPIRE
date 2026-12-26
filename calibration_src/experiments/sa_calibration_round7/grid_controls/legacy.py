"""Allow the original preview Cancel and certify the subsequent Leave on witnessed empty-belt screens."""
from dataclasses import replace
from silent_env.observation import schema

EVENTS=schema()["enums"]["Event"]
GRID_GAP="native_grid_cancel_potions_and_other_optional_controls_unverified"
RESULT_GAP="native_grid_result_optional_controls_unverified"
ORIGINS={"neow","bonfire_basic","living_wall","rest"}
RESULTS={(1,10,EVENTS["NEOW"]+1):110, (1,3,EVENTS["LIVING_WALL"]+1):110,
         (1,3,EVENTS["BONFIRE_SPIRITS"]+1):110, (7,2,0):171}


def complete(frame,mask):
    return replace(frame, supported_actions=mask, policy_mask=mask, action_gaps=())


def install(engine):
    inner=engine._inner
    render,after=inner._render,inner._after_confirm

    def grid():
        f=render()
        p=inner._page
        if (not p or p.source_kind not in ORIGINS or f.page not in ("GRID","GRID_CONFIRM")
                or f.action_gaps!=(GRID_GAP,) or any(f.state.vector[17:22])):
            return f
        slots=p.allowed
        v=f.state.vector
        if len(p.grid.options)!=int(v[1769]) and f.page=="GRID":
            return f
        if tuple(p.grid.options[j][2]+203 for j in range(len(p.grid.options)))!=v[2684:2684+len(p.grid.options)]:
            return f
        if f.page=="GRID":
            # The bonfire can also offer a rare card with a different reward.
            if p.source_kind=="rest" or set(slots)!=set(range(len(p.grid.options))):
                return f
            legal={110+i for i in slots}
            if legal!={i for i,ok in enumerate(f.supported_actions) if ok}:
                return f
            out=complete(f,f.supported_actions)
        else:
            if p.grid.pending not in slots or [i for i,x in enumerate(f.supported_actions) if x]!=[172]:
                return f
            out=complete(f,tuple(i in (172,173) for i in range(len(f.supported_actions))))
        inner._current=out
        return out

    def result(parent,before,selected):
        source=inner._page.source_kind if inner._page else None
        f=after(parent,before,selected)
        v=f.state.vector
        a=RESULTS.get((int(v[6]),int(v[8]),int(v[9])))
        if (source in ORIGINS and f.page=="GRID_RESULT" and f.action_gaps==(RESULT_GAP,) and a==inner._result_action
                and a is not None and not any(v[17:22]) and v[:3]==parent.state.vector[:3] and v[706:898]==parent.state.vector[706:898]
                and parent.state.vector[6]==5 and [i for i,x in enumerate(f.supported_actions) if x]==[a]):
            inner._current=complete(f,f.supported_actions)
            return inner._current
        return f
    inner._render,inner._after_confirm=grid,result
    return engine


def project(f,engine):
    if f.page not in ("GRID","GRID_CONFIRM","GRID_RESULT"):
        return f
    proved=engine._inner._current
    if (proved is not None and proved.page==f.page and proved.engine_steps==f.engine_steps and proved.policy_mask is not None
            and not proved.action_gaps and set(f.action_gaps)<={GRID_GAP,RESULT_GAP}
            and proved.supported_actions==f.supported_actions[:len(proved.supported_actions)]
            and not any(f.supported_actions[len(proved.supported_actions):])):
        return complete(f,f.supported_actions)
    return f
