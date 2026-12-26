from dataclasses import replace
from ..following_combat.session import decision_pages
from . import proof
family=proof.horn.family
IDS={family.MONSTERS[x]+1 for x in ['EXPLODER','SPIKER']}
def install_engine(e):return e
def install(owner):
    p=decision_pages(owner);parent=p._publish;back=p._backing;previous=None
    def publish(f):
        nonlocal previous
        before=p._source;old,previous=previous,None;out=parent(f);v=f.state.vector
        if f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in IDS or f.action_gaps or f.policy_mask!=f.supported_actions:return out
        raw=back._raw;env=back._source._env;inspect=family.r3.ordinary.observer().inspect
        if raw is not back._source._current or raw.engine_steps!=f.engine_steps or not proof.actors(w:=inspect(env)):return out
        a=getattr(p,'_last_action',None);keep=False
        if old and before is old[0] and a in old[2] and before.engine_steps+1==f.engine_steps and before.state.vector[3:10]==v[3:10]:
            start,trial,bind,latent,tracked=old;dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
            if dead and out.action_gaps in ((),('death_boundary_unknown',)) and family.checked_bindings(f,raw,env,dead,False):
                pre=inspect(trial)
                if a==170 and proof.victim(pre,w) is not None:keep=proof.verify(latent,trial,bind[a],env)
                elif tracked and proof.old.roster(pre)==proof.old.roster(w) and trial.is_valid(bind[a]) and trial.step(bind[a]):
                    keep=tuple(trial.observe())==tuple(env.observe()) and proof.old.other_state_matches(trial,env) and proof.old.blast.counter().same_streams(trial,env)
                if keep:
                    state=list(out.state.vector)
                    for j in dead:
                        at=993+j*52+10;state[at:at+42]=[0]*42
                    p.phase=family.r3.phase.CLEAR
                    out=p._current=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        if not out.action_gaps and out.policy_mask==f.supported_actions and (keep or w['alive']>=2):
            table={b.policy_id:b.simulator_id for b in raw.bindings if b.operation=='fixed' and f.supported_actions[b.policy_id] and (b.policy_id==170 or keep)}
            if table:previous=(f,env.clone(),table,proof.horn.moves(proof.horn.backend(env)),keep)
        return out
    p._publish=publish;return owner
