"""Keep the verified remaining enemy targets after a shackled Fungi dies or a Horn Shiv kills a Cultist."""
from dataclasses import replace
from . import thorns
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.fungal_parasite import session as fungi
from ...death_family import session as battle
from ...ordinary_pairs import horn,horn_shuffle
from ..following_combat.session import decision_pages, CARDS, RELICS
from ..gremlin_thieves.probe import FIELD

POWERS={**fungi.fungi.POWER_FIELDS,'SHACKLED':battle.STATUS['SHACKLED']}
fungus=bind(fungi.corpse,fungi=SimpleNamespace(POWER_FIELDS=POWERS))
CULTIST=battle.MONSTERS['CULTIST']+1
SHIV=CARDS['SHIV']+1
PEN=RELICS['PEN_NIB']+1
WRIST=RELICS['WRIST_BLADE']+1
STRIKE=CARDS['STRIKE_GREEN']+1
ROWS=battle.r3.ordinary.rows

def shiv_gain(before,after,raw_action,old_cards,new_cards,old_ex,new_ex):
    if not 10<=raw_action<60:return False
    target,index=divmod(raw_action-10,10)
    hand,discard,draw,*tail=old_cards
    if not draw or index>=len(hand) or target>=3:return False
    card=hand[index]
    if card[0]!=SHIV or card[4]!=0 or card[5]:return False
    a,b=before.state.vector,after.state.vector
    if a[:4]!=b[:4] or a[902]!=b[902] or b[901]!=a[901]+1:return False
    pre,post=ROWS(a),ROWS(b)
    if any(left!=right for i,(left,right) in enumerate(zip(pre,post)) if i!=target):return False
    relics=dict(zip(a[32:112:2],a[33:112:2]))
    relevant={name for name,i in FIELD.items() if name.startswith('status_') and a[i]}
    if relevant-{'status_pen_nib','status_strength'}:return False
    damage=(4+(2 if card[2] else 0)+4*(WRIST in relics)+a[FIELD['status_strength']])
    empowered=a[FIELD['status_pen_nib']]>0
    damage*=2 if empowered else 1
    if (a[FIELD['status_weak']] or pre[target][battle.STATUS['VULNERABLE']] or
            not 0<pre[target][1]<=damage-pre[target][3] or post[target][1]!=0 or post[target][6] or
            not pre[target][6] or pre[target][2]!=post[target][2] or b[FIELD['status_pen_nib']]):return False
    if PEN in relics:
        now=dict(zip(b[32:112:2],b[33:112:2]))
        if now[PEN]!=(1 if empowered else relics[PEN]+1):return False
    return (new_cards==(hand[:index]+hand[index+1:]+draw[-1:],discard,draw[:-1],*tail) and
            new_ex==old_ex+((card[0],card[1],card[4]),))

def attach(owner):
    pages=decision_pages(owner);previous=pages._publish;e=pages._backing
    if pages._source is not None or getattr(pages,'_city_shiv_and_spores',False):raise ValueError('Install once before reset')
    recent=None;last=set();identity=None
    def publish(frame):
        nonlocal recent,last,identity
        before=pages._source;old=recent;recent=None
        result=previous(frame);v=frame.state.vector
        rows=ROWS(v);ids=tuple(int(r[0]) for r in rows if r[0])
        is_pair=ids==(fungi.PARASITE,fungi.FUNGI)
        if (v[4:9]!=(2,20,9,1,5) or not (is_pair or ids==(CULTIST,)*3) or frame.page!='DELEGATED'):
            last=set();identity=None;return result
        key=(tuple(v[3:10]),tuple((r[0],r[2]) for r in rows if r[0]))
        if key!=identity:identity=key;last=set()
        raw=e._raw;env=e._source._env
        if raw is not e._source._current or frame.engine_steps!=raw.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        w=battle.r3.ordinary.observer().inspect(env)
        if frame.done:
            if env.lost and before is not None and last:
                state=list(result.state.vector)
                for i in last:state[1003+52*i:1045+52*i]=[0]*42
                pages._current=replace(result,state=replace(result.state,vector=tuple(state)))
                return pages._current
            return result
        cards=horn.cards(e);ex=tuple(tuple(x) for x in horn_shuffle.reader().read(env)[0]) if not is_pair else ()
        recent=(frame,cards,ex)
        if is_pair:
            if not fungus(frame,w):return result
            dead={1}
        else:
            if not w['has_horn']:return result
            hit=battle.casualties(frame,dict(w,has_horn=False))
            if not hit or hit[1]:return result
            dead=set(hit[0])
        if not last<=dead:return result
        new=dead-last
        if new:
            a=getattr(pages,'_last_action',None)
            if (old is None or old[0] is not before or type(a) is not int or not 0<=a<len(before.supported_actions)
                    or not before.supported_actions[a] or before.engine_steps+1!=frame.engine_steps or len(new)!=1):
                return result
            target,=new
            targeted=10<=a<60 and (a-10)//10==target
            if is_pair:
                if not targeted:return result
                pre=before.state.vector;r=ROWS(pre)[1]
                hand,discard,*other=old[1]
                slot=(a-10)%10
                if slot>=len(hand):return result
                card=hand[slot]
                if (card[0]!=STRIKE or not 0<r[1]<=6 or r[3] or
                    r[battle.STATUS['SHACKLED']]<=0 or rows[1][10:]!=r[10:] or
                    rows[0]!=ROWS(pre)[0] or v[FIELD['status_vulnerable']]!=pre[FIELD['status_vulnerable']]+2 or
                    v[FIELD['block']]!=pre[FIELD['block']]+pre[FIELD['status_after_image']] or
                    cards!=(hand[:slot]+hand[slot+1:],discard+(card,),*other) or
                    v[:3]!=pre[:3] or v[901]!=pre[901]-card[4]):return result
            elif targeted:
                if not shiv_gain(before,frame,a,old[1],cards,old[2],ex):return result
            elif a!=170 or not thorns.observed(before,frame,target,old[1],cards,old[2],ex):return result
        if not dead:return result
        if not (w['input']==1 and not w['queue'] or w['input']==2 and raw.hand_order.active):return result
        hand=w['input']==2
        if frame.action_gaps or frame.policy_mask!=frame.supported_actions or not battle.checked_bindings(frame,raw,env,dead,hand):return result
        if result.action_gaps and result.action_gaps!=('death_boundary_unknown',):return result
        state=list(result.state.vector)
        for i in dead-new:state[1003+52*i:1045+52*i]=[0]*42
        last=dead
        partial=hand and bool(raw.hand_order.selected)
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(state)),supported_actions=frame.supported_actions,
                              policy_mask=None if partial else frame.supported_actions,action_gaps=('additional_hand_replacement_unverified',) if partial else ())
        return pages._current
    pages._publish=publish;pages._city_shiv_and_spores=True
    return owner
