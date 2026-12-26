"""Keep a verified original turn outcome while one legal discard choice is edited and committed."""
from dataclasses import replace
from ..registered_turn_casualties import causal
from ..following_combat.session import decision_pages
family=causal.horn.family
def install_engine(e):return e
def boundary(w):
    return (w['in_battle'] and w['undecided'] and not w['over'] and w['input'] in (1,2) and w['alive']>0 and
            not any(w[k] for k in ('card_queue','end_queued','turn_ended')) and
            w['physical_order']==list(range(len(w['rows']))) and
            all(m['id'] in causal.ACTORS and not any(m[k] for k in ('half_dead','escaping','will_escape')) for m in w['rows']) and
            bool(w['has_horn'])!=bool(w['has_specimen']))
def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing;saved=None;anchor=None
    def publish(f):
        nonlocal saved,anchor
        before=pages._source;old,saved=saved,None;out=parent(f);v=f.state.vector
        if f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in causal.IDS:
            anchor=None;return out
        raw=back._raw;env=back._source._env
        if raw is not back._source._current or raw.engine_steps!=f.engine_steps:
            anchor=None;return out
        w=family.r3.ordinary.observer().inspect(env)
        if not boundary(w):
            anchor=None;return out
        a=getattr(pages,'_last_action',None)
        key=(v[3:10],w['turn'],causal.direct.roster(w))
        if anchor and key!=anchor:anchor=None
        if old and old[0] is before and before.engine_steps+1==f.engine_steps and a in old[2]:
            prev,trial,bind,bw=old
            if a==170 and not out.action_gaps and causal.changed(bw,w) is not None and causal.proof(trial,bind[a],env):
                anchor=key
            elif anchor and (f.action_gaps or f.policy_mask!=f.supported_actions):anchor=None
            elif anchor and w['input']==1 and not w['queue'] and out.action_gaps==('death_boundary_unknown',):
                dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
                if (causal.direct.roster(bw)==causal.direct.roster(w) and family.checked_bindings(f,raw,env,dead,False) and
                        trial.is_valid(bind[a]) and trial.step(bind[a]) and tuple(trial.observe())==tuple(env.observe()) and
                        causal.direct.other_state_matches(trial,env) and causal.horn.moves(causal.horn.backend(trial))==causal.horn.moves(causal.horn.backend(env))
                        and causal.direct.blast.counter().same_streams(trial,env)):
                    pages.phase=family.r3.phase.CLEAR
                    out=pages._current=replace(out,policy_mask=f.policy_mask,supported_actions=f.supported_actions,action_gaps=())
        if anchor and w['input']==2:
            meta=raw.choice_metadata['selection']
            if not raw.hand_order.active or meta['task_name']!='DISCARD' or meta['pick_count']!=1 or meta['can_pick_zero']:anchor=None
        if anchor:
            # Enemies whose deaths completed on the previous enemy turn cannot reacquire their faded icons.
            s=list(out.state.vector)
            for j,m in enumerate(w['rows']):
                if not m['targetable']:
                    start=993+j*52+10;s[start:start+42]=[0]*42
            out=pages._current=replace(out,state=replace(out.state,vector=tuple(s)))
        if (anchor or w['input']==1 and w['alive']>=2) and not out.action_gaps and out.policy_mask==f.supported_actions:
            table={b.policy_id:b.simulator_id for b in raw.bindings if f.supported_actions[b.policy_id] and
                   (anchor or b.policy_id==170)}
            if table:saved=(f,env.clone(),table,w)
        return out
    pages._publish=publish
    return owner
