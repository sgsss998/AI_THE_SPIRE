"""Continue combat using a corpse only after its retirement was established on an earlier public turn."""
from dataclasses import replace
from ..registered_secret_fungus_turn import session as turn
from ..registered_retired_turns import session as retired
from ..following_combat.session import decision_pages

install_engine=turn.install_engine

def install(owner):
    pages=decision_pages(owner);back=pages._backing;previous=pages._publish;armed=None
    def publish(f):
        nonlocal armed
        old,armed=armed,None
        prior=pages._source;out=previous(f);raw=back._raw;env=back._source._env
        if (f.done or f.page!='DELEGATED' or f.state.vector[5:8]!=(20,9,1) or raw is not back._source._current
            or raw.engine_steps!=f.engine_steps or f.action_gaps or f.policy_mask!=f.supported_actions):return out
        if (f.state.vector[993]!=retired.family.MONSTERS['FUNGI_BEAST']+1 or f.state.vector[1045]!=f.state.vector[993]
            or any(f.state.vector[17:22])):return out
        pre_mask=tuple(f.supported_actions)
        w=retired.family.r3.ordinary.observer().inspect(env)
        if (not turn.settled(w) or w['rows'][0]['powers']!={'CHOKED':3,'SPORE_CLOUD':2}
            or not retired.family.checked_bindings(f,raw,env,{0},False)):return out
        # The prior public turn/transition qualified the already-expired powers. Require exact
        # source frame, unchanged roster, and a second real kernel transition with those effects removed.
        if old and old[0] is prior and f.engine_steps==prior.engine_steps+1 and f.state.vector[3:10]==prior.state.vector[3:10]:
            action=getattr(pages,'_last_action',None);old_frame,old_rows,allowed,simulation=old
            if (action in allowed and retired.identity(old_rows)==retired.identity(w)
                and ((w['turn']==old_rows['turn'] and action!=170) or (w['turn']==old_rows['turn']+1 and action==170))
                and out.action_gaps in ((),('death_boundary_unknown',))
                and turn.control(simulation,allowed[action],old_rows,env)):
                vec=list(out.state.vector);vec[1003:1045]=[0]*42
                out=pages._current=replace(out,state=replace(out.state,vector=tuple(vec)),supported_actions=pre_mask,policy_mask=pre_mask,action_gaps=())
                pages.phase=retired.family.r3.phase.CLEAR
        if not out.action_gaps and out.policy_mask==pre_mask and not any(out.state.vector[1003:1045]) and any(raw.raw_base[1003:1045]):
            options={b.policy_id:b.simulator_id for b in raw.bindings if b.operation=='fixed' and pre_mask[b.policy_id]}
            if options:armed=f,w,options,env.clone()
        return out
    pages._publish=publish
    return owner
