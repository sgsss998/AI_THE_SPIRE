"""Open the checked physical menu after an end-turn poison casualty and its one proved relic effect."""
from dataclasses import replace
from ..following_combat.session import decision_pages
from . import causal
family=causal.horn.family
def install_engine(e):return e
def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing;cache=None
    if pages._source is not None or getattr(pages,'_turn_poison_casualty',False):raise ValueError('Fresh turn publisher required')
    def publish(f):
        nonlocal cache
        before=pages._source;prior,cache=cache,None;out=parent(f);v=f.state.vector
        if f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in causal.IDS or f.action_gaps or f.policy_mask!=f.supported_actions:return out
        raw=back._raw;env=back._source._env
        if raw is not back._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
        w=family.r3.ordinary.observer().inspect(env)
        if not causal.valid(w):return out
        a=getattr(pages,'_last_action',None);traced=False
        if (prior and before is prior[0] and before.engine_steps+1==f.engine_steps and before.state.vector[3:10]==v[3:10] and a in prior[2]):
            _,copy,bindings,previous,bw=prior;dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
            if dead and out.action_gaps in ((),('death_boundary_unknown',)) and family.checked_bindings(f,raw,env,dead,False):
                if a==170 and causal.changed(bw,w) is not None:
                    traced=causal.proof(copy,bindings[a],env)
                elif previous and causal.direct.roster(bw)==causal.direct.roster(w) and copy.is_valid(bindings[a]) and copy.step(bindings[a]):
                    traced=(tuple(copy.observe())==tuple(env.observe()) and causal.direct.other_state_matches(env,copy) and
                            causal.horn.moves(causal.horn.backend(copy))==causal.horn.moves(causal.horn.backend(env)) and causal.direct.blast.counter().same_streams(copy,env))
                if traced:
                    state=list(out.state.vector)
                    for j in dead:
                        at=993+52*j+10;state[at:at+42]=[0]*42
                    pages.phase=family.r3.phase.CLEAR
                    out=pages._current=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        if not out.action_gaps and out.policy_mask==f.supported_actions and (traced or w['alive']>=2):
            table={z.policy_id:z.simulator_id for z in raw.bindings if z.operation=='fixed' and f.supported_actions[z.policy_id] and (z.policy_id==170 or traced)}
            if table:cache=(f,env.clone(),table,traced,w)
        return out
    pages._publish=publish;pages._turn_poison_casualty=True
    return owner
