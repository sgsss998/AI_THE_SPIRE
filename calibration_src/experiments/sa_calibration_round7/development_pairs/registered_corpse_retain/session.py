"""Honor the optional hand retention before a real turn transition with an earlier, retired enemy."""
from dataclasses import replace
from ..registered_retired_turns import session as prior
from ..following_combat.session import decision_pages
from ..retail_combat.retained_split import retained_menu
family=prior.family

def inspect(e,f):
    w=family.r3.ordinary.observer().inspect(e._source._env)
    if prior.settled(w):return w,False
    if not retained_menu(e,f) or w['input']!=2 or w['queue']!=3:return
    normal=dict(w,input=1,queue=0)
    if prior.settled(normal):return w,True

def verified(trial,wire,before,actual):
    dead={j for j,m in enumerate(before['rows']) if not m['targetable']}
    for j in dead:
        row=before['rows'][j]
        if not prior.editor().clear_retired(trial,before['turn'],trial.steps,j,family.MONSTERS[row['id']],row['max']):return False
    if not trial.is_valid(wire) or not trial.step(wire):return False
    read=family.r3.ordinary.observer().inspect;left,right=read(actual),read(trial)
    if prior.identity(left)!=prior.identity(right) or any(a!=right[k] for k,a in left.items() if k!='rows'):return False
    for j,(a,b) in enumerate(zip(left['rows'],right['rows'],strict=True)):
        if j not in dead:
            if a!=b:return False
        elif b['powers'] or dict(a,powers={})!=b:return False
    return (prior.causal.other_state_matches(actual,trial) and prior.causal.blast.counter().same_streams(actual,trial)
            and prior.causal.horn.moves(prior.causal.horn.backend(actual))==prior.causal.horn.moves(prior.causal.horn.backend(trial)))

def install_engine(e):return e
def install(owner):
    pages=decision_pages(owner);back=pages._backing;parent=pages._publish;pending=None
    def publish(f):
        nonlocal pending
        before=pages._source;last,pending=pending,None;out=parent(f);v=f.state.vector;raw=back._raw
        if (f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in prior.IDS or raw is not back._source._current or
                raw.engine_steps!=f.engine_steps or f.action_gaps or f.policy_mask!=f.supported_actions):return out
        observed=inspect(back,f)
        if not observed:return out
        w,hands=observed;env=back._source._env;a=getattr(pages,'_last_action',None);active=False
        if (last and before is last[0] and before.engine_steps+1==f.engine_steps and v[3:10]==before.state.vector[3:10] and
                prior.identity(w)==prior.identity(last[1]) and a in last[4]):
            old=last[1];edited=last[2] and hands and old['turn']==w['turn']
            entered=not last[2] and a==170 and hands and old['turn']==w['turn']
            confirmed=last[2] and a==172 and not hands and old['turn']+1==w['turn']
            dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
            if ((entered or edited or confirmed) and out.action_gaps in ((),('death_boundary_unknown',),('additional_hand_replacement_unverified',)) and
                    family.checked_bindings(f,raw,env,dead,hands) and verified(last[3],last[4][a],old,env)):
                values=list(out.state.vector)
                # End on the earlier turn was fully witnessed; all retired icons had already faded.
                for j in dead:
                    at=993+j*52+10
                    if any(last[5][at:at+42]):return out
                    values[at:at+42]=[0]*42
                gaps=('additional_hand_replacement_unverified',) if hands and raw.hand_order.selected else ()
                pages.phase=family.r3.phase.CLEAR
                out=pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=f.supported_actions,
                    policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
                active=hands
        if active or not hands and not out.action_gaps and out.policy_mask==f.supported_actions:
            table={b.policy_id:b.simulator_id for b in raw.bindings if f.supported_actions[b.policy_id] and
                    (active or b.policy_id==170)}
            if table:pending=f,w,hands,env.clone(),table,out.state.vector
        return out
    pages._publish=publish
    return owner
