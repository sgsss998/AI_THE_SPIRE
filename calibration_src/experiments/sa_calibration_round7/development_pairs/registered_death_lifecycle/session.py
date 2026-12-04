"""Publish the ordinary live-target menu after one witnessed on-death Horn settlement."""
from dataclasses import replace
from ..following_combat.session import decision_pages
from . import horn
family=horn.family

def install_engine(e):return e
def install(owner):
    pages=decision_pages(owner)
    if pages._source is not None or getattr(pages,'_death_lifecycle_horn',False):raise ValueError('Fresh lifecycle owner required')
    prior=pages._publish;back=pages._backing;saved=None
    def publish(f):
        nonlocal saved
        before=pages._source;previous,saved=saved,None;out=prior(f)
        raw=back._raw;env=back._source._env;v=f.state.vector
        if (f.page!='DELEGATED' or f.done or v[5:8]!=(20,9,1) or horn.horn.HORN not in v[32:112:2]
                or raw is not back._source._current or raw.engine_steps!=f.engine_steps or f.action_gaps
                or f.policy_mask!=f.supported_actions):return out
        w=family.r3.ordinary.observer().inspect(env)
        if not horn.ordinary(w) or any(x['id'] not in family.COMPANIONS for x in w['rows']):return out
        a=getattr(pages,'_last_action',None)
        restored=False
        aligned=(previous and before is previous[0] and type(a) is int and a in previous[2]
                 and before.engine_steps+1==f.engine_steps and before.state.vector[3:10]==v[3:10])
        if aligned and out.action_gaps==('death_boundary_unknown',):
            dead={j for j,x in enumerate(w['rows']) if not x['targetable'] and x['hp']==0}
            if dead and family.checked_bindings(f,raw,env,dead,False):
                copy,bindings,tracked=previous[1:]
                if tracked and horn.same_lifecycle(family.r3.ordinary.observer().inspect(copy),w):
                    restored=horn.continues(copy,bindings[a],env)
                elif 10<=a<60:
                    restored=horn.result(back,(copy,before,bindings[a],(a-10)//10),env)
                if restored:
                    pages.phase=family.r3.phase.CLEAR
                    out=pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        elif aligned and previous[3] and not out.action_gaps:
            restored=horn.same_lifecycle(family.r3.ordinary.observer().inspect(previous[1]),w)
        if not out.action_gaps and out.policy_mask==f.supported_actions and (restored or w['alive']>=2):
            bindings={b.policy_id:b.simulator_id for b in raw.bindings if b.operation=='fixed' and out.supported_actions[b.policy_id]
                      and (10<=b.policy_id<60 or restored and (0<=b.policy_id<10 or b.policy_id==170))}
            if bindings:saved=(f,env.clone(),bindings,restored)
        return out
    pages._publish=publish;pages._death_lifecycle_horn=True
    return owner
