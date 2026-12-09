"""Keep a one-card discard decision open after a verified casualty."""
from dataclasses import replace
from . import chaos
from ...combat_edges.last_stops.choices.session import probe
from ...death_family import session as battle
from ...ordinary_pairs import horn,horn_shuffle
from ..following_combat.session import decision_pages,CARDS
from ..gremlin_thieves.probe import FIELD
from ...shop_range.audit import POT

SURVIVOR=CARDS['SURVIVOR']+1
THROW=CARDS['DAGGER_THROW']+1
ACRO=CARDS['ACROBATICS']+1
MONSTERS=battle.MONSTERS
ORDINARY={MONSTERS[n]+1 for n in (battle.COMPANIONS|{'SHELLED_PARASITE','POINTY','ROMEO','BEAR'})}

def piles(env):
    return tuple(tuple(tuple(c) for c in pile) if i<4 else tuple(pile)
                 for i,pile in enumerate(probe().cards(env,env.steps)))

def menu(frame,raw,env):
    info=raw.choice_metadata;sel=info['selection'];order=raw.hand_order
    if (not order.active or not sel['combat_select_active'] or sel['task_name']!='DISCARD' or not sel['multi_task']
            or sel['pick_count']!=1 or sel['can_pick_zero'] or sel['can_pick_any_number']
            or frame.state.vector[26:29]!=(21,1,len(order.selected)) or info['packet_sha256']!=raw.packet_sha256):return False
    hand=piles(env)[0];n=len(hand);display=tuple(sel['candidate_hand_display_order']);rows=info['choices']
    if (not 2<=n<=10 or len(rows)!=n or set(order.all)!=set(range(n)) or set(display)!=set(range(n)) or tuple(i for i in display if i not in order.selected)!=order.remaining or len(order.selected)>1
            or tuple(sel['selected_original_slots_in_order'])!=order.selected):return False
    for j,(d,card) in enumerate(zip(rows,hand)):
        ref=d['source_ref'];identity=d['card_identity'];offset=1253+6*j
        if (d['slot']!=j or d['sim_action']!=81+j or ref['container']!='bc.cards.hand' or ref['public_slot']!=j
                or identity['observation_id']!=card[0] or frame.state.vector[offset]!=card[0]
                or frame.state.vector[offset+5]!=int(j in order.selected)):return False
    return True

def start(engine,before,frame,raw,old_cards,new_cards,a,shuffle,final_shuffle):
    old,new=before.state.vector,frame.state.vector
    if old[3:10]!=new[3:10] or old[902]!=new[902] or old[1:3]!=new[1:3] or before.engine_steps+1!=frame.engine_steps:return False
    if type(a) is not int or not 0<=a<len(before.supported_actions) or not before.supported_actions[a]:return False
    if 70<=a<75:return chaos.observed(engine,before,frame,a,old_cards,new_cards)
    if a>=60:return False
    pain=sum(c[0]==CARDS['PAIN']+1 for c in old_cards[0])
    if old[0]-pain!=new[0]:return False
    j=a%10;hand,discard,draw,*tail=old_cards
    if j>=len(hand):return False
    card=hand[j];cid=card[0]
    if card[5] or card[4]<0 or new[901]!=old[901]-card[4]:return False
    removed=hand[:j]+hand[j+1:]
    pre,post=battle.r3.ordinary.rows(old),battle.r3.ordinary.rows(new)
    if cid==SURVIVOR:
        block=max(0,(11 if card[2] else 8)+old[FIELD['status_dexterity']])
        if old[FIELD['status_frail']]:block=int(block*.75)
        return (a<10 and pre==post and new_cards==(removed,discard,draw,*tail)
                and new[900]==old[900]+block)
    if cid==THROW and 10<=a<60:
        target=(a-10)//10
        if target>=len(pre) or not pre[target][6] or any(l!=r for i,(l,r) in enumerate(zip(pre,post)) if i!=target):return False
        r=pre[target];q=post[target];damage=(12 if card[2] else 9)+old[FIELD['status_strength']]
        if old[FIELD['status_weak']]:damage*=.75
        if r[battle.STATUS['VULNERABLE']]:damage*=1.5
        if old[FIELD['status_pen_nib']]:damage*=2
        if q[:1]+q[2:3]!=r[:1]+r[2:3] or q[1]!=max(0,r[1]-max(0,int(damage)-r[3])):return False
        count=1
    elif cid==ACRO and a<10 and pre==post:
        count=4 if card[2] else 3
    else:return False
    take=min(count,10-len(removed))
    if len(draw)>=take:
        return new_cards==(removed+tuple(reversed(draw[-take:])),discard,draw[:-take],*tail) and shuffle==final_shuffle
    shuffled,words=horn_shuffle.deck(discard,shuffle);more=take-len(draw)
    return (len(shuffled)>=more and new_cards==(removed+tuple(reversed(draw))+tuple(reversed(shuffled[-more:])),(),shuffled[:-more],*tail)
            and words==final_shuffle)

def actor_rows(frame,w):
    if not w['in_battle'] or not w['undecided'] or w['over'] or w['turn_ended'] or w['end_queued'] or w['steps']!=frame.engine_steps:return None
    rows=battle.r3.ordinary.rows(frame.state.vector);actors=w['rows']
    order=w['physical_order']
    if [j for j in order if j!=-1]!=list(range(len(actors))) or len(order)>5 or not 2<=len(actors)<=5:return None
    dead=[]
    for i,(r,m) in enumerate(zip(rows,actors)):
        if (r[0] not in ORDINARY or r[:4]!=(MONSTERS[m['id']]+1,m['hp'],m['max'],m['block']) or bool(r[6])!=m['targetable']
                or any(m[k] for k in ('escaping','half_dead','will_escape'))):return None
        if r[1]==0 and not r[6] and r[4]:dead.append(i)
        elif r[1]<=0 or not r[6]:return None
    if not dead or len(actors)-len(dead)!=w['alive']:return None
    return dead

def attach(owner):
    pages=decision_pages(owner);prev=pages._publish;engine=pages._backing
    context=None;prior=None;settled=None
    def publish(f):
        nonlocal context,prior,settled
        before=pages._source;issued=getattr(pages,'_last_action',None);last=prior
        previous_public=last[3] if last is not None else None;prior=None
        result=prev(f);v=f.state.vector;raw=engine._raw
        if (f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in ORDINARY
                or raw is not engine._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]):
            context=None;settled=None;return result
        env=engine._source._env
        cards=horn.cards(engine);words=horn_shuffle.stream(env) if (not cards[2] or context is not None or raw.hand_order.active) else None
        prior=(f,cards,words,result,raw.hand_order.selected)
        active=raw.hand_order.active and raw.choice_metadata['selection']['task_name']=='DISCARD'
        identity=(tuple(v[3:10]),tuple((r[0],r[2]) for r in battle.r3.ordinary.rows(v) if r[0]))
        if settled and settled[0]!=identity:settled=None
        if not active:
            finished=context is not None and issued==172
            context=None
            if not finished and settled is None:return result
            w=battle.r3.ordinary.observer().inspect(env);dead=actor_rows(f,w)
            if not dead or w['input']!=1 or w['queue']:
                settled=None;return result
            if finished:
                if (not last or len(last[4])!=1 or last[1][0][last[4][0]] not in cards[1] or
                        last[1][0][last[4][0]] in cards[0]):
                    settled=None;return result
                settled=(identity,tuple(dead))
            if settled!=(identity,tuple(dead)):
                settled=None;return result
            if (result.action_gaps!=('death_boundary_unknown',) or f.policy_mask!=f.supported_actions or f.action_gaps
                    or not battle.checked_bindings(f,raw,env,set(dead),False)):return result
        else:
            w=battle.r3.ordinary.observer().inspect(env);dead=actor_rows(f,w)
            if not dead or w['input']!=2 or not menu(f,raw,env):context=None;return result
            if context is None:
                if not (last and last[0] is before and previous_public is not None and previous_public.supported_actions[issued]
                    and start(engine,before,f,raw,last[1],cards,issued,last[2],words if last[2] is not None else None)):
                    return result
                context=(tuple(v[3:10]),cards)
            if context!=(tuple(v[3:10]),cards):context=None;return result
            if result.action_gaps!=('death_boundary_unknown',):return result
            # Selection, replacement and inventory routes are exposed by the parent hand controller.
            if (f.policy_mask!=f.supported_actions or f.action_gaps or
                    not battle.checked_bindings(f,raw,env,set(dead),True)):return result
        state=list(result.state.vector)
        for i in dead:
            base=993+52*i
            if before.state.vector[base+1]==0:
                state[base+3]=previous_public.state.vector[base+3]
                state[base+10:base+52]=[0]*42
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(state)),supported_actions=f.supported_actions,
                               policy_mask=f.supported_actions,action_gaps=())
        prior=(f,cards,words,pages._current,raw.hand_order.selected)
        return pages._current
    pages._publish=publish
    return owner
