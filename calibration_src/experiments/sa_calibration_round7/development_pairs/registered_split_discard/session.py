"""Carry the two retired parents through a one-card discard on the same living slime roster."""
from dataclasses import replace
from ..registered_child_split_lifecycle import lineage as life
from ..registered_ordinary_lethal import causal
from ..registered_louse_dagger_turn.session import DAGGER,discard
from ..following_combat.session import decision_pages
from ...selection_inventory import belt

battle=life.boss.battle

def inspect(frame,raw,env):
    v=frame.state.vector
    if (frame.done or frame.page!='DELEGATED' or v[4:9]!=(1,20,9,1,7) or frame.engine_steps!=env.steps or
        v[993:1253]!=raw.raw_base[993:1253] or frame.action_gaps or frame.policy_mask!=frame.supported_actions):return
    rows=life.ROWS(v);ids=tuple(z[0] for z in rows)
    if ids not in life.AFTER:return
    side=life.AFTER.index(ids);w=battle.r3.ordinary.observer().inspect(env)
    if (len(w['rows'])!=4 or tuple(w['physical_order'])!=life.core.ORDERS[side] or not w['in_battle'] or
        not w['undecided'] or w['input'] not in (1,2) or w['alive']!=3 or
        any(w[k] for k in ('over','card_queue','end_queued','turn_ended')) or
        (w['input']==1 and w['queue']) or (w['input']==2 and not discard(raw))):return
    if not all((r['hp'],r['max'],r['block'],r['targetable'])==(z[1],z[2],z[3],bool(z[6])) and
               not any(r[k] for k in ('half_dead','escaping','will_escape')) for r,z in zip(w['rows'],rows)):return
    dead={j for j,r in enumerate(w['rows']) if not r['targetable']}
    if dead!={3 if side==0 else 1} or any(w['rows'][j]['id']!='INVALID = 0' for j in dead):return
    drops=()
    if not battle.checked_bindings(frame,raw,env,dead,w['input']==2):
        if w['input']!=2:return
        inventory=belt.menu(frame,raw)
        if not inventory or inventory[1] or not inventory[2] or not inventory[0]:return
        drops=tuple(sorted(inventory[0]))
        if any(belt.POT.get(int(v[17+a-105]))!='FAIRY_POTION' or not frame.supported_actions[a] for a in drops):return
        mask=tuple(bit and i not in drops for i,bit in enumerate(frame.supported_actions))
        bare=replace(frame,supported_actions=mask,policy_mask=mask)
        if not battle.checked_bindings(bare,raw,env,dead,True):return
    return (tuple(v[3:10]),side,tuple((z[0],z[2],z[6]) for z in rows)),w['input'],drops

def same_move(trial,move,actual):
    if isinstance(move,tuple):
        slot,wire=move;v=tuple(trial.observe());expected=list(v);expected[17+slot]=0
        belt.kernel().apply(trial,trial.steps,int(v[26]),slot,wire,False)
        if tuple(trial.observe())!=tuple(expected):return False
    elif not trial.is_valid(move) or not trial.step(move):return False
    return (tuple(trial.observe())==tuple(actual.observe())
            and causal.other_state_matches(actual,trial) and causal.blast.counter().same_streams(actual,trial)
            and causal.horn.moves(causal.horn.backend(actual))==causal.horn.moves(causal.horn.backend(trial)))

def same_lineage(old,new):
    if new is None or old==new:return True
    if old is None or type(old) is not type(new):return False
    field='parent' if hasattr(old,'parent') else 'acid'
    a,b=getattr(old,field),getattr(new,field)
    # A retired parent cannot roll another move during a same-turn hand edit.
    return (a[:7]==b[:7] and a[10:]==b[10:] and not a[6] and replace(new,**{field:a})==old)

def install_engine(e):return e
def install(owner):
    pages=decision_pages(owner);back=pages._backing;prior=pages._publish;saved=None
    def publish(f):
        nonlocal saved
        previous=pages._source;last,saved=saved,None;out=prior(f);raw=back._raw;v=f.state.vector
        if f.done or f.page!='DELEGATED' or v[4:9]!=(1,20,9,1,7) or raw is not back._source._current:return out
        env=back._source._env;view=inspect(f,raw,env)
        if not view:return out
        identity,ready,drops=view
        native=getattr(back,'_r7_native_slimes',None);following=getattr(back,'_r7_following_split',None)
        active=False
        if last and previous is last[0] and identity==last[1] and previous.engine_steps+1==f.engine_steps:
            choices,old_native,old_following,trial,tracked=last[2:]
            a=getattr(pages,'_last_action',None)
            if (a in choices and (tracked or ready==2) and out.action_gaps in ((),('death_boundary_unknown',),('additional_hand_replacement_unverified',))
                    and same_move(trial,choices[a],env)):
                # Exactly one projector owns the original five-slot order, including both retired parents.
                unchanged=(native,following)==(old_native,old_following)
                retained=(previous.state.vector[902]==v[902] and same_lineage(old_native,native)
                          and same_lineage(old_following,following))
                if (not native and not following) or unchanged or retained:
                    native,following=old_native,old_following
                    back._r7_native_slimes=native;back._r7_following_split=following
                    if out.action_gaps==('death_boundary_unknown',):
                        gaps=('additional_hand_replacement_unverified',) if ready==2 and raw.hand_order.selected else ()
                        pages.phase=battle.r3.phase.CLEAR
                        out=pages._current=replace(out,action_gaps=gaps,policy_mask=None if gaps else f.policy_mask,supported_actions=f.supported_actions)
                    active=True
        if bool(native)==bool(following):return out
        if active or (ready==1 and not out.action_gaps):
            choices={r.policy_id:r.simulator_id for r in raw.bindings if f.supported_actions[r.policy_id] and
                     (active or 10<=r.policy_id<60 and v[1253+6*(r.policy_id%10)]==DAGGER)}
            if active:
                for a in drops:
                    slot=a-105;choices[a]=(slot,int(v[17+slot]))
            if choices:saved=(f,identity,choices,native,following,env.clone(),active)
        return out
    pages._publish=publish
    return owner
