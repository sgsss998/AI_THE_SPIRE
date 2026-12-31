"""Carry the original five slime positions across an optional retain choice at end of turn."""
from dataclasses import replace
from ..registered_split_discard import session as discard
from ..retail_combat.retained_split import retained_menu
from ..following_combat.session import decision_pages

def shape(frame, engine):
    raw=engine._raw
    if (frame.done or frame.page!='DELEGATED' or frame.state.vector[4:9]!=(1,20,9,1,7) or
        frame.action_gaps or frame.policy_mask!=frame.supported_actions or raw is not engine._source._current or
        raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=frame.state.vector[993:1253]):return
    rows=discard.life.ROWS(frame.state.vector)
    ids=tuple(r[0] for r in rows)
    if ids not in discard.life.AFTER:return
    w=discard.battle.r3.ordinary.observer().inspect(engine._source._env)
    side=discard.life.AFTER.index(ids)
    if (w['alive']!=3 or tuple(w['physical_order'])!=discard.life.core.ORDERS[side] or not w['in_battle'] or
        not w['undecided'] or any(w[k] for k in ('over','turn_ended','card_queue','end_queued')) or
        any(m['half_dead'] or m['will_escape'] or m['escaping'] or
            (m['hp'],m['max'],m['block'],m['targetable'])!=(z[1],z[2],z[3],bool(z[6])) for m,z in zip(w['rows'],rows))):return
    hand=w['input']==2
    if hand:
        if w['queue']!=3 or not retained_menu(engine,frame):return
    elif w['input']!=1 or w['queue']:return
    dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
    if dead!={3 if side==0 else 1} or not discard.battle.checked_bindings(frame,raw,engine._source._env,dead,hand):return
    return (tuple(frame.state.vector[3:10]),side,tuple((r[0],r[2],r[6]) for r in rows)),w,hand

def install_engine(engine):return engine
def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing;saved=None
    def publish(frame):
        nonlocal saved
        previous=pages._source;last,saved=saved,None;out=parent(frame)
        view=shape(frame,back)
        if not view:return out
        pose,w,hand=view;raw=back._raw;env=back._source._env
        marks=(getattr(back,'_r7_native_slimes',None),getattr(back,'_r7_following_split',None))
        active=False
        if last and previous is last[0] and pose==last[1] and frame.engine_steps==previous.engine_steps+1:
            _,_,before,before_hand,anchors,commands,trial=last;a=getattr(pages,'_last_action',None)
            entered=a==170 and not before_hand and hand and w['turn']==before['turn']
            edited=before_hand and hand and w['turn']==before['turn']
            finished=before_hand and not hand and a==172 and w['turn']==before['turn']+1
            if (a in commands and (entered or edited or finished) and
                ((not any(marks)) or all(discard.same_lineage(old,new) for old,new in zip(anchors,marks))) and
                out.action_gaps in ((),('death_boundary_unknown',),('additional_hand_replacement_unverified',)) and
                discard.same_move(trial,commands[a],env)):
                back._r7_native_slimes,back._r7_following_split=anchors;marks=anchors
                if out.action_gaps==('death_boundary_unknown',):
                    selected=hand and raw.hand_order.selected
                    gaps=('additional_hand_replacement_unverified',) if selected else ()
                    pages.phase=discard.battle.r3.phase.CLEAR
                    out=pages._current=replace(out,action_gaps=gaps,policy_mask=None if gaps else frame.policy_mask,supported_actions=frame.supported_actions)
                active=hand
        if bool(marks[0])==bool(marks[1]):return out
        if active or not hand and not out.action_gaps and out.policy_mask==frame.supported_actions:
            commands={b.policy_id:b.simulator_id for b in raw.bindings if frame.supported_actions[b.policy_id] and (active or b.policy_id==170)}
            if commands:saved=frame,pose,w,hand,marks,commands,env.clone()
        return out
    pages._publish=publish
    return owner
