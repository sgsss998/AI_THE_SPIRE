"""Correct Thrash's queued block when the Jaw Worm dies to thorns before gaining it."""
from dataclasses import replace
from experiments.sa_calibration_round7.death_family import session as family
from ..fairy import hand as fairy_hand
from ..fairy.retain import session as retain
from ...discard import session as discard

THORNS = 983
WORM = family.MONSTERS['JAW_WORM'] + 1
THRASH_INTENT = 4

def corrected(before, frame, raw, witness, last_action, retained):
    v = frame.state.vector
    previous = before.state.vector
    actors = witness['rows']
    if (tuple(actor['id'] for actor in actors) != ('JAW_WORM',) * 3 or
            v[4:9] != (3,20,9,1,5) or previous[3:10] != v[3:10]):
        return None
    key = (v[3], tuple(a['max'] for a in actors))
    rows = family.r3.ordinary.rows(v)
    old = family.r3.ordinary.rows(previous)
    proven = set()
    for i,(actor,row,prior) in enumerate(zip(actors,rows,old)):
        if not (row[:7] == (WORM,0,actor['max'],5,1,0,0) and actor['block'] == 5):
            continue
        fresh = (last_action == 170 and previous[902] + 1 == v[902]
                 and prior[0] == WORM and prior[2] == row[2] and 0 < prior[1] <= previous[THORNS]
                 and prior[3:8] == (0,0,0,1,THRASH_INTENT) and prior[8] > 0
                 and not prior[family.STATUS['POISON']])
        same = (retained is not None and retained[0] == key and i in retained[1]
                and prior[:3] == row[:3])
        if not (fresh or same):
            return None
        proven.add(i)
    if not proven:
        return None
    values = list(v)
    for i in proven:
        values[993+52*i+3] = 0
    norm = replace(frame,state=replace(frame.state,vector=tuple(values)))
    actors = [dict(a,block=0) if i in proven else a for i,a in enumerate(actors)]
    split = family.casualties(norm,dict(witness,rows=actors))
    if split is None or split[1] or not proven <= set(split[0]):
        return None
    for dead in split[0]:
        if dead in proven or old[dead][1] == 0:
            begin = 993+52*dead
            values[begin+10:begin+52] = (0,)*42
    return tuple(values), set(split[0]), (key,proven)

def attach(owner):
    node = owner
    while not isinstance(node,family.r3.TransitionSession):
        node = next((vars(node)[s] for s in ('delegate','base','owner','_owner') if s in vars(node)),None)
        if node is None:
            raise RuntimeError('Missing physical combat publisher')
    pages = node.pages
    if pages._source is not None or getattr(pages,'_thorns_jaw',False):
        raise RuntimeError('Install once before reset')
    previous = pages._publish
    retained = None
    def publish(frame):
        nonlocal retained
        before = pages._source
        last = getattr(pages,'_last_action',None)
        out = previous(frame)
        v = frame.state.vector
        if (before is None or frame.done or frame.page != 'DELEGATED' or v[4:9] != (3,20,9,1,5)
                or before.state.vector[3:10] != v[3:10]):
            retained = None
            return out
        e = pages._backing
        raw = e._raw
        if (frame.action_gaps or frame.policy_mask != frame.supported_actions or raw is not e._source._current
                or pages._source is not frame or raw.engine_steps != frame.engine_steps or raw.raw_base[993:1253] != v[993:1253]):
            return out
        if not any(v[993+52*i:997+52*i] == (WORM,0,v[995+52*i],5) for i in range(3)):
            retained=None
            return out
        kernel=e._source._env
        w=family.r3.ordinary.observer().inspect(kernel)
        result=corrected(before,frame,raw,w,last,retained)
        if result is None:
            retained=None
            return out
        values,dead,retained=result
        if w['input']==1 and not w['queue']:
            proven=family.checked_bindings(frame,raw,kernel,dead,False)
        elif w['input']==2 and raw.hand_order.active:
            proven=(fairy_hand.menu(frame,raw,kernel) or discard.menu(e,frame,raw) or retain.physical(frame,raw,kernel))
        else:
            proven=False
        if not proven or out.action_gaps != ('death_boundary_unknown',) or any(out.supported_actions):
            return out
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=values),supported_actions=frame.supported_actions,
                               policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    pages._thorns_jaw=True
    return owner
