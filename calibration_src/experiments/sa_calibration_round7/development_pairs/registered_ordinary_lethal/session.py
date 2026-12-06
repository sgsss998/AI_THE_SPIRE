"""Preserve only complete live-target bindings after a proved ordinary lethal card."""
from dataclasses import replace
from ..following_combat.session import decision_pages
from . import causal,anger
family=causal.horn.family

install_engine=anger.install
def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing;saved=None
    if getattr(pages,'_ordinary_lethal_controls',False) or pages._source is not None:raise ValueError('Fresh combat publisher required')
    def publish(f):
        nonlocal saved
        before=pages._source;old,saved=saved,None;out=parent(f);v=f.state.vector
        if f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in causal.ACTOR_IDS or f.action_gaps or f.policy_mask!=f.supported_actions:return out
        raw=back._raw;env=back._source._env
        if raw is not back._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
        obs=family.r3.ordinary.observer();w=obs.inspect(env)
        if not causal.stable(w):return out
        a=getattr(pages,'_last_action',None);tracking=False
        if (old and before is old[0] and before.state.vector[3:10]==v[3:10] and before.engine_steps+1==f.engine_steps and a in old[2]):
            before,copy,bindings,previous,prior_world,state=old
            dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
            if dead and out.action_gaps==('death_boundary_unknown',) and family.checked_bindings(f,raw,env,dead,False):
                if previous and causal.same_projection(prior_world,w):
                    if anger.replay(copy,bindings[a]):
                        matches=(obs.inspect(copy)==w and tuple(copy.observe())==tuple(env.observe()) and
                                  causal.horn.moves(causal.horn.backend(copy))==causal.horn.moves(causal.horn.backend(env)) and
                                  causal.other_state_matches(env,copy) and causal.blast.counter().same_streams(copy,env))
                        tracking=previous if matches else None
                elif 10<=a<60:
                    slot=(a-10)//10
                    mode=causal.result(before,f,copy,bindings[a],env,slot)
                    tracking=(mode,slot) if mode else None
                if tracking:
                    s=list(out.state.vector)
                    for j in dead:
                        if not prior_world['rows'][j]['targetable']:
                            start=993+52*j+10
                            for k in range(start,start+42):
                                if state[k]==0:s[k]=0
                    if previous and previous[0]=='blast' and previous[1] in dead:
                        # The blast has resolved and another input has since completed. Use the settled corpse.
                        start=993+52*previous[1]+10
                        s[start:start+42]=[0]*42
                    pages.phase=family.r3.phase.CLEAR
                    out=pages._current=replace(out,state=replace(out.state,vector=tuple(s)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
            elif previous and not out.action_gaps and causal.same_projection(prior_world,w):tracking=previous
        if not out.action_gaps and out.policy_mask==f.supported_actions and (tracking or w['alive']>=2):
            bindings={b.policy_id:b.simulator_id for b in raw.bindings if b.operation=='fixed' and
                      f.supported_actions[b.policy_id] and (10<=b.policy_id<60 or tracking and (b.policy_id<10 or b.policy_id==170))}
            if bindings:saved=(f,env.clone(),bindings,tracking,w,out.state.vector)
        return out
    pages._publish=publish;pages._ordinary_lethal_controls=True
    return owner
