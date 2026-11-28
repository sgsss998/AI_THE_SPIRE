"""Keep each Darkling in its physical slot while the original creature waits to revive."""
from dataclasses import replace
from ...death_family import session as family
from silent_env.interface import InterfaceMismatch
DARKLING=family.MONSTERS['DARKLING']+1

def waiting(frame,witness):
    rows=family.r3.ordinary.rows(frame.state.vector)
    if any(any(row) for row in rows[3:]) or [row[0] for row in rows[:3]]!=[DARKLING]*3:return None
    if witness['physical_order']!=[0,1,2] or len(witness['rows'])!=3:return None
    paused=set()
    for i,(raw,a) in enumerate(zip(rows,witness['rows'])):
        if (a['id']!='DARKLING' or a['escaping'] or a['will_escape'] or
                (a['hp'],a['max'],a['block'])!=raw[1:4] or a['max']<=0 or
                a['half_dead']!=bool(raw[5]) or a['targetable']!=bool(raw[6])):return None
        if a['half_dead']:
            if a['targetable'] or a['hp']!=0 or a['powers']:return None
            paused.add(i)
        elif not a['targetable'] or a['hp']<=0:return None
    return paused if paused and len(paused)==3-witness['alive'] and witness['alive'] else None

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_darklings',False):raise InterfaceMismatch('Install before reset')
    old=pages._publish
    def publish(f):
        last=pages._source;result=old(f);v=f.state.vector
        if (f.done or v[4:9]!=(3,20,9,1,5) or last is None or last.state.vector[3:8]!=v[3:8]
                or f.page!='DELEGATED' or v[993]!=DARKLING or pages._source is not f
                or f.action_gaps or f.policy_mask!=f.supported_actions):return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        w=family.r3.ordinary.observer().inspect(e._source._env)
        if (not w['in_battle'] or not w['undecided'] or w['over'] or w['steps']!=f.engine_steps
                or any(w[k] for k in ('queue','card_queue','end_queued','turn_ended','has_horn','has_specimen'))):return result
        paused=waiting(f,w);hand=w['input']==2 and raw.hand_order.active
        if not paused or not(hand or w['input']==1) or not family.checked_bindings(f,raw,e._source._env,paused,hand):return result
        partial=hand and bool(raw.hand_order.selected)
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,supported_actions=f.supported_actions,policy_mask=None if partial else f.supported_actions,
                               action_gaps=('additional_hand_replacement_unverified',) if partial else ())
        return pages._current
    pages._publish=publish;pages._darklings=True
    return owner
