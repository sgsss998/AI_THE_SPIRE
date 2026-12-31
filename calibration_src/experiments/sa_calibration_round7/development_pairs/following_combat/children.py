"""Retain the original five physical positions after a large slime splits with Gremlin Horn equipped."""
from dataclasses import replace
from ...dome import descendants as five
from ...double_split import session as seven
from ...death_family import session as battle
from ...ordinary_pairs import horn
from .session import decision_pages,normal_draw,split_draw,ENERGIZED,RELICS,CARDS,P

DRAW_NEXT=P['offset']+next(i for i,f in enumerate(P['fields']) if f['name']=='status_draw_card_next_turn')
def predator_gain(before,after,slot,target,old,new):
    hand,discard,draw,*tail=old[0]
    if not draw or slot>=len(hand):return False
    card=hand[slot]
    if card[0]!=CARDS['PREDATOR']+1 or card[4]!=2 or card[5]:return False
    a,b=before.state.vector,after.state.vector
    pre,post=five.HOUSE.ROWS(a),five.HOUSE.ROWS(b)
    victim=pre[target]
    if (not 0<victim[1]<=15+5*bool(card[2]) or victim[3] or not victim[6] or
            post[target][:3]!=(victim[0],0,victim[2]) or post[target][6] or
            any(left!=right for i,(left,right) in enumerate(zip(pre,post)) if i!=target)):
        return False
    return (a[:10]==b[:10] and a[902]==b[902] and b[901]==a[901]-2+1 and
            b[DRAW_NEXT]==a[DRAW_NEXT]+2 and new[1:]==old[1:] and
            new[0]==(hand[:slot]+hand[slot+1:]+draw[-1:], discard+(card,), draw[:-1], *tail))

def attach(owner):
    pages=decision_pages(owner)
    if pages._source is not None or getattr(pages,'_horn_children',False):raise ValueError('Install once before reset')
    engine=pages._backing;old=pages._publish
    pending=None;mark=None;last_dead=set();last_rows=None;prior_cards=None;discard_cards=None
    def publish(f):
        nonlocal pending,mark,last_dead,last_rows,prior_cards,discard_cards
        open_discard,discard_cards=discard_cards,None
        before=pages._source;parent=getattr(pages,'_split_boss_row',None);offered,pending=pending,None
        prev_actors=last_rows;last_rows=None;prev_cards=prior_cards;prior_cards=None
        result=old(f);v=f.state.vector;raw=engine._raw
        if f.done or v[4:9]!=(1,20,9,1,7) or horn.HORN not in v[32:112:2] or f.page!='DELEGATED':
            mark=None;last_dead=set();return result
        if raw is not engine._source._current or raw.engine_steps!=f.engine_steps or v[993:1253]!=raw.raw_base[993:1253]:return result
        rows=five.HOUSE.ROWS(v);ids=tuple(r[0] for r in rows)
        if ids==(five.LARGE[0],five.HOUSE.INVALID,five.LARGE[1],0,0):
            sign=five.sign(engine,f)
            if sign:pending=(f,sign,split_draw(engine))
            mark=None;last_dead=set();return result
        layouts=((five.MEDIUM[0],five.MEDIUM[0],five.LARGE[1],five.HOUSE.INVALID,0),
                 (five.LARGE[0],five.HOUSE.INVALID,five.MEDIUM[1],five.MEDIUM[1],0))
        doubled=ids==(*seven.MEDIUM,0)
        if ids not in layouts and not doubled:mark=None;last_dead=set();return result
        w=battle.r3.ordinary.observer().inspect(engine._source._env);actors=w['rows'];a=getattr(pages,'_last_action',None)
        if (len(actors)!=4 or w['steps']!=f.engine_steps or not w['undecided'] or not w['in_battle']
                or any(w[k] for k in ('card_queue','end_queued','turn_ended','over','has_specimen'))
                or any((battle.MONSTERS.get(z['id'],-1)+1 if z['id']!='INVALID = 0' else five.HOUSE.INVALID,
                        z['hp'],z['max'],z['block'],z['targetable'])!=(r[0],*r[1:4],bool(r[6])) or
                       any(z[k] for k in ('escaping','will_escape','half_dead')) for z,r in zip(actors,rows))):return result
        cards=split_draw(engine);prior_cards=cards;last_rows=rows
        if doubled:
            if tuple(w['physical_order'])!=seven.ORDER or not mark:return result
            if not prev_actors:return result
            # The existing seven-position projection independently checks the exact original parent/child slots.
            if tuple(r[0] for r in prev_actors)!=ids:
                if (before is None or a!=170 or not prev_cards or not normal_draw(prev_cards,cards) or
                        before.state.vector[902]+1!=v[902] or v[901]!=3+(RELICS['ECTOPLASM']+1 in v[32:112:2])+before.state.vector[ENERGIZED]):
                    return result
                last_dead=set()
        else:
            side=layouts.index(ids)
            if tuple(w['physical_order'])!=five.ORDERS[side]:return result
            if mark is None:
                if (not offered or offered[0] is not before or side not in offered[1] or a!=170 or
                        not normal_draw(offered[2],cards) or
                        v[901]!=3+(RELICS['ECTOPLASM']+1 in v[32:112:2])+before.state.vector[ENERGIZED]):return result
                mark=five.lineage(before.state.vector,v,None,side,parent)
                if not mark:return result
                last_dead={3 if side==0 else 1}
            if mark.side!=side or mark.floor!=v[3] or mark.size!=rows[side*2][2]:return result
            engine._r7_following_split=mark
        dead={i for i,z in enumerate(actors) if not z['targetable']}
        if (not last_dead<=dead or any(actors[i]['hp'] or actors[i]['block'] or
                set(actors[i]['powers'])-battle.RESIDUAL for i in dead)):return result
        if dead!=last_dead:
            if len(dead-last_dead)!=1 or not prev_cards or before is None or type(a) is not int or not 10<=a<60:return result
            target,slot=divmod(a-10,10)
            if target not in dead-last_dead:return result
            if not (horn.gain(before,f,slot,target,prev_cards[0],cards[0]) or
                    predator_gain(before,f,slot,target,prev_cards,cards)):return result
            last_dead=dead
        hand=w['input']==2 and raw.hand_order.active
        if hand:
            selection=raw.choice_metadata['selection']
            if (not prev_cards or before is None or any(v[17:22]) or prev_actors!=rows or
                    selection['task_name']!='DISCARD' or selection['pick_count']!=1 or
                    not selection['combat_select_active'] or selection['can_pick_zero'] or
                    selection['can_pick_any_number'] or set(raw.hand_order.all)!=set(range(len(cards[0][0])))):
                return result
            if open_discard is None:
                if (type(a) is not int or not 0<=a<min(10,len(prev_cards[0][0])) or
                        prev_cards[0][0][a][0]!=CARDS['SURVIVOR']+1 or
                        cards[0][0]!=prev_cards[0][0][:a]+prev_cards[0][0][a+1:] or
                        cards[0][1:]!=prev_cards[0][1:] or raw.hand_order.selected):
                    return result
            elif open_discard!=cards:
                return result
            discard_cards=cards
        elif w['input']!=1 or w['queue']:return result
        partial=bool(hand and raw.hand_order.selected)
        gaps=('additional_hand_replacement_unverified',) if partial else ()
        if (set(f.action_gaps)-set(gaps) or (not partial and f.policy_mask!=f.supported_actions) or
                not battle.checked_bindings(f,raw,engine._source._env,dead,hand)):return result
        if result.action_gaps!=('death_boundary_unknown',) and set(result.action_gaps)-set(gaps):return result
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(result,supported_actions=f.supported_actions,policy_mask=None if partial else f.policy_mask,action_gaps=gaps)
        return pages._current
    pages._publish=publish;pages._horn_children=True
    return owner
