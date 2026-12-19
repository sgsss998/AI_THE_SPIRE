"""Keep certified retired parents in place while Survivor or Acrobatics edits a discard."""
from dataclasses import replace
from .history import RetiredRows
from ..registered_split_discard import session as old
from ..following_combat.session import CARDS,decision_pages
from ...double_split.session import SevenPositions,ORDER,MEDIUM
battle=old.battle
SKILLS={CARDS[k]+1 for k in ('SURVIVOR','ACROBATICS')}

def marks(pages,back,seven,order):
    if len(order)==3:
        born=getattr(pages,'_split_boss_row',None)
        if born and born[1][:3]==(old.life.core.HOUSE.PARENT,0,150):return born
    if len(order)==5:
        one=getattr(back,'_r7_native_slimes',None);two=getattr(back,'_r7_following_split',None)
        if bool(one)!=bool(two):return one,two
    if len(order)==7 and seven and seven.verified_layout and seven.ghosts:return seven.ghosts

def view(f,back):
    v=f.state.vector;raw=back._raw
    if (f.done or f.page!='DELEGATED' or v[4:9]!=(1,20,9,1,7) or
            raw is not back._source._current or raw.engine_steps!=f.engine_steps or f.action_gaps or
            f.policy_mask!=f.supported_actions or v[993:1253]!=raw.raw_base[993:1253]):return
    env=back._source._env;w=battle.r3.ordinary.observer().inspect(env)
    order=tuple(w['physical_order']);rows=old.life.ROWS(v);ids=tuple(z[0] for z in rows)
    if order==(0,-1,2):valid=ids==old.life.BEFORE
    elif order in old.life.core.ORDERS:valid=ids==old.life.AFTER[old.life.core.ORDERS.index(order)]
    else:valid=order==ORDER and ids==(*MEDIUM,0)
    if (not valid or not w['alive'] or w['input'] not in (1,2) or not w['in_battle'] or not w['undecided'] or
            any(w[k] for k in ('over','card_queue','turn_ended','end_queued')) or any(any(m[k] for k in ('half_dead','will_escape','escaping')) for m in w['rows']) or
            any((m['hp'],m['max'],m['block'],m['targetable'])!=(z[1],z[2],z[3],bool(z[6])) for m,z in zip(w['rows'],rows)) or
            w['input']==1 and w['queue'] or w['input']==2 and not old.discard(raw)):return
    return order,w

def menu(f,back,w):
    raw=back._raw;env=back._source._env;dead={j for j,m in enumerate(w['rows']) if not m['targetable']};hand=w['input']==2
    if battle.checked_bindings(f,raw,env,dead,hand):return ()
    inv=old.belt.menu(f,raw)
    if not hand or not inv or inv[1] or not inv[2] or not inv[0]:return
    drops=tuple(sorted(inv[0]));v=f.state.vector
    if any(old.belt.POT.get(int(v[17+a-105]))!='FAIRY_POTION' or not f.supported_actions[a] for a in drops):return
    mask=tuple(bit and k not in drops for k,bit in enumerate(f.supported_actions))
    if battle.checked_bindings(replace(f,supported_actions=mask,policy_mask=mask),raw,env,dead,True):return drops

def install_engine(e):return e
def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing;pending=None
    seven=owner
    while seven is not None and type(seven) is not SevenPositions:
        seven=next((vars(seven)[k] for k in ('delegate','base','owner','_owner') if k in vars(seven)),None)
    def publish(f):
        nonlocal pending
        before=pages._source;last,pending=pending,None;out=parent(f);shape=view(f,back)
        if not shape:return out
        order,w=shape;mark=marks(pages,back,seven,order);v=f.state.vector;env=back._source._env
        active=False;hand=w['input']==2;anchor=(tuple(v[3:10]),w['turn'],order,w['rows'])
        if (last and before is last[0] and before.engine_steps+1==f.engine_steps and anchor==last[1] and
                (last[5] or hand) and out.action_gaps in ((),('death_boundary_unknown',),('additional_hand_replacement_unverified',))):
            a=getattr(pages,'_last_action',None);oldmark=last[2];drops=menu(f,back,w)
            complete=mark==oldmark or len(order)==5 and (not mark or all(old.same_lineage(x,y) for x,y in zip(oldmark,mark)))
            if a in last[3] and drops is not None and complete and old.same_move(last[4],last[3][a],env):
                if len(order)==5:
                    back._r7_native_slimes,back._r7_following_split=oldmark;mark=oldmark
                if out.action_gaps==('death_boundary_unknown',):
                    gaps=('additional_hand_replacement_unverified',) if hand and back._raw.hand_order.selected else ()
                    pages.phase=battle.r3.phase.CLEAR
                    out=pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
                active=True
        if not mark:return out
        if active or not hand and not out.action_gaps:
            commands={b.policy_id:b.simulator_id for b in back._raw.bindings if f.supported_actions[b.policy_id] and
                (active or b.policy_id<10 and int(v[1253+6*b.policy_id]) in SKILLS)}
            if active:
                for a in menu(f,back,w) or ():
                    slot=a-105;commands[a]=(slot,int(v[17+slot]))
            if commands:pending=f,anchor,mark,commands,env.clone(),active
        return out
    pages._publish=publish
    return RetiredRows(owner,back)
