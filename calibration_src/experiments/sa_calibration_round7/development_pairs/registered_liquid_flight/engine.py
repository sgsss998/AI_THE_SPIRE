"""Complete the original set-to-zero then late Soul reset before publishing one immutable packet."""
from numbers import Integral
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ..registered_liquid_return_family import session as family
from ..registered_hand_bottle_rules.bark import souls

def install(e):
    if hasattr(e,'_pending_single_souls'):return e
    old=e.step;e._pending_single_souls=();e._finished_single_soul=None
    def step(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;mem=getattr(e,'_single_memory',None);pending=e._pending_single_souls
            if (not pending or f is None or f.page!=family.memory.PAGE or not mem or isinstance(a,bool) or
                    not isinstance(a,Integral) or not 110<=a<110+len(mem[2]) or mem[2][int(a)-110][1] not in pending):
                return old(a,frame_id=frame_id,action_version=action_version)
            raw,hand,pile=mem;env=e._source._env;idx=int(a)-110;chosen=pile[idx];op=81+idx
            if (frame_id!=f.frame_id or raw is not e._raw or raw is not e._source._current or env.steps!=raw.engine_steps or
                    family.memory.objects(env)!=(hand,pile)):raise StaleFrameError('Selected discard occurrence changed')
            if action_version!=f.action_version:raise InterfaceMismatch('Wrong Liquid Memories contract')
            if not f.supported_actions[a] or not env.is_valid(op):raise UnverifiedSemanticsError('Disabled card choice')
            e._current=None;e._single_memory=None
            if not env.step(op) or env.steps!=raw.engine_steps+1:raise InterfaceMismatch('Expected exactly one original card selection')
            intermediate=(*chosen[:4],min(chosen[4],0),*chosen[5:]);rest=pile[:idx]+pile[idx+1:]
            if family.memory.objects(env)!=(hand+(intermediate,),rest):raise InterfaceMismatch('Wrong card or temporary potion cost')
            restored=souls.restore_returned(env,env.steps,pending,(intermediate,))
            final=(*chosen[:4],chosen[3],*chosen[5:])
            if restored!=(chosen[1],) or family.memory.objects(env)!=(hand+(final,),rest):raise InterfaceMismatch('Soul landed on a different card')
            e._finished_single_soul=(int(a),env.steps,hand+(final,),rest)
            return e._refresh(raw,op)[1]
    e.step=step
    return e

def attach(owner,e):
    pages=family.decision_pages(owner);old=pages._publish;last=None
    def publish(f):
        nonlocal last
        previous=last;out=old(f);last=out;receipt=e._finished_single_soul
        if receipt is None:return out
        e._finished_single_soul=None
        action,n,hand,pile=receipt
        if (previous is None or previous.page!=family.memory.PAGE or getattr(pages,'_last_action',None)!=action
                or f.engine_steps!=n or f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions
                or family.memory.objects(e._source._env)!=(hand,pile) or out.action_gaps not in ((),family.base.UNKNOWN)):
            raise InterfaceMismatch(f'Soul receipt mismatch: previous={None if previous is None else previous.page}, action={getattr(pages, '_last_action',None)}, step={f.engine_steps}/{n}, page={f.page}, gaps={f.action_gaps}/{out.action_gaps}, mask={f.policy_mask==f.supported_actions}, piles={family.memory.objects(e._source._env)==(hand,pile)}')
        j=family.eligible_board(e,f,1)
        if j is None or not family.battle.checked_bindings(f,e._raw,e._source._env,{j},False):
            raise InterfaceMismatch('Could not bind returned card, target and final cost to physical menu')
        from dataclasses import replace
        start=993+j*52
        result=family.retain_body(replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=()),j,previous.state.vector[start:start+52])
        pages.phase=family.battle.r3.phase.CLEAR;pages._current=result;last=result
        return result
    pages._publish=publish

def lethal_discard(before,after,action,old_hand,old_discard,e):
    v=before.state.vector;z=after.state.vector
    if (after.done or before.page!='DELEGATED' or after.page!='DELEGATED' or not 10<=action<60 or
            v[3:10]!=z[3:10] or after.engine_steps!=before.engine_steps+1 or v[902]!=z[902] or
            after.action_gaps or family.memory.POTION not in z[17:22] or any(z[souls.START:souls.START+106])):return ()
    target,slot=divmod(action-10,10);j=993+52*target
    if (slot>=len(old_hand) or v[j+1]<=0 or z[j+1] or z[j]!=v[j] or z[j+6]
            or family.eligible_board(e,e._current,1)!=target):return ()
    _,pile=family.memory.objects(e._source._env)
    if len(pile)!=len(old_discard)+1 or pile[:-1]!=old_discard or pile[-1][1]!=old_hand[slot][1]:return ()
    return souls.from_append(old_discard,pile)
