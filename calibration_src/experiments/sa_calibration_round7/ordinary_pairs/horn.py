"""Preserve the Horn's earned energy and the physical top card after a lethal targeted attack."""
from dataclasses import replace
from ..death_family import session as family
from ..combat_edges.last_stops.choices.session import cards
from ..shop_range.audit import REL
from silent_env.interface import InterfaceMismatch

HORN=next(i for i,name in REL.items() if name=='GREMLIN_HORN')
ATTACKS={family.schema()['enums']['CardId'][name]+1 for name in ('STRIKE_GREEN','FLYING_KNEE')}
ROWS=family.r3.ordinary.rows


def gain(before,after,source,target,old_cards,new_cards):
    a,b=before.state.vector,after.state.vector
    if after.engine_steps!=before.engine_steps+1 or a[902]!=b[902] or a[3:10]!=b[3:10]:
        return False
    hand,discard,draw=old_cards[:3]
    if source>=len(hand) or not draw or hand[source][0] not in ATTACKS or hand[source][4]!=1 or hand[source][5]:
        return False
    spent=hand[source]
    pre,post=ROWS(a),ROWS(b)
    if not (pre[target][1]>0 and pre[target][6] and post[target][1]==0 and not post[target][6]):
        return False
    if pre[target][:1]+pre[target][2:3]!=post[target][:1]+post[target][2:3]:
        return False
    if any(x!=y for i,(x,y) in enumerate(zip(pre,post)) if i!=target):
        return False
    return (a[901]==b[901] and a[:3]==b[:3]
            and new_cards[0]==hand[:source]+hand[source+1:]+draw[-1:]
            and new_cards[1]==discard+(spent,) and new_cards[2]==draw[:-1])


def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing ordinary combat session')
    pages=layer.pages
    if pages._source is not None or getattr(pages,'_r7_checked_horn',False):
        raise InterfaceMismatch('Attach once before combat')
    previous=pages._publish
    snapshot=None
    confirmed=None
    def publish(frame):
        nonlocal snapshot,confirmed
        before=pages._source
        old=snapshot
        snapshot=None
        result=previous(frame)
        v=frame.state.vector
        if frame.done or v[5:8]!=(20,9,1) or HORN not in v[32:112:2] or frame.page!='DELEGATED':
            confirmed=None
            return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=frame.engine_steps or v[993:1253]!=raw.raw_base[993:1253]:
            confirmed=None
            return result
        w=family.r3.ordinary.observer().inspect(e._source._env)
        if (not w['has_horn'] or w['input']!=1 or w['queue'] or not w['in_battle'] or
                any(row['id'] not in family.COMPANIONS for row in w['rows'])):
            confirmed=None
            return result
        physical=cards(e)
        snapshot=(frame,physical)
        found=family.casualties(frame,dict(w,has_horn=False))
        if not found or found[1]:
            confirmed=None
            return result
        dead=tuple(found[0])
        key=(tuple(v[3:10]),tuple((m['id'],m['max']) for m in w['rows']),dead)
        if confirmed!=key:
            confirmed=None
            aid=getattr(pages,'_last_action',None)
            if old is None or old[0] is not before or not isinstance(aid,int) or not 10<=aid<60 or not before.supported_actions[aid]:
                return result
            t,source=divmod(aid-10,10)
            if t not in dead or not gain(before,frame,source,t,old[1],physical):
                return result
            confirmed=key
        if frame.action_gaps or frame.policy_mask!=frame.supported_actions or not family.checked_bindings(frame,raw,e._source._env,set(dead),False):
            return result
        values=list(result.state.vector)
        for j in dead:
            if before and ROWS(before.state.vector)[j][1]==0:
                values[1003+52*j:1045+52*j]=[0]*42
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),supported_actions=frame.supported_actions,
                               policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    pages._r7_checked_horn=True
    return owner
