"""Clear the observed spent spores on the following turn; keep the kernel action map bijective."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_secret_fungus import session as selection
from ..registered_retired_turns import session as retired

def settled(w):
    if (not w['in_battle'] or not w['undecided'] or w['input']!=1 or w['physical_order']!=[0,1] or w['alive']!=1
            or any(w[k] for k in ('queue','card_queue','over','turn_ended','end_queued','has_horn','has_specimen'))):return False
    a,b=w['rows']
    return (a['id']==b['id']=='FUNGI_BEAST' and not a['hp'] and not a['targetable'] and b['targetable'] and b['hp']>0
            and a['powers'] in ({},{'CHOKED':3,'SPORE_CLOUD':2})
            and not any(r[k] for r in (a,b) for k in ('half_dead','escaping','will_escape')))

control=bind(retired.control,settled=settled)
install_engine=selection.install_engine

def install(owner):
    pages=selection.decision_pages(owner);back=pages._backing;previous=pages._publish;pending=None;end=None
    def show(f):
        nonlocal pending,end
        proof,pending=pending,None
        last,end=end,None
        source=pages._source;out=previous(f)
        action=getattr(pages,'_last_action',None)
        if f.page==selection.skill.GRID:
            pending=selection.capture(back,f)
            return out
        raw=back._raw;env=back._source._env
        if (f.done or f.page!='DELEGATED' or raw is not back._source._current or f.engine_steps!=raw.engine_steps
            or f.action_gaps or f.policy_mask!=f.supported_actions):return out
        if proof and proof[0] is source and action==111 and not out.action_gaps and out.policy_mask==out.supported_actions:
            if {j for j,on in enumerate(out.supported_actions) if on}=={170} and len(raw.bindings)==1:
                w=retired.family.r3.ordinary.observer().inspect(env)
                if settled(w) and w['rows'][1]['powers']=={'SPORE_CLOUD':2} and raw.bindings[0].policy_id==170:
                    end=f,w,raw.bindings[0].simulator_id,env.clone()
            return out
        if not last or last[0] is not source or action!=170 or out.action_gaps!=('death_boundary_unknown',):return out
        before,pre,eid,trial=last;v=f.state.vector;b=before.state.vector
        if (f.engine_steps!=before.engine_steps+1 or b[3:10]!=v[3:10] or v[:3]!=b[:3] or v[898:903]!=(v[0],v[1],0,3,b[902]+1)
            or v[selection.VULNERABLE]!=1 or raw.raw_base[993:1253]!=v[993:1253]):return out
        w=retired.family.r3.ordinary.observer().inspect(env)
        if not settled(w) or w['turn']!=pre['turn']+1 or w['rows'][1]['hp']!=pre['rows'][1]['hp']:return out
        if w['rows'][1]['powers']!={'SPORE_CLOUD':2,'STRENGTH':5}:return out
        if not retired.family.checked_bindings(f,raw,env,{0},False) or not control(trial,eid,pre,env):return out
        vector=list(out.state.vector);vector[1003:1045]=[0]*42
        pages.phase=retired.family.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(vector)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=show
    return owner
