"""Read A193 HAND rows using the signed public display position already stored in S3118."""
from dataclasses import dataclass
from experiments.hand_binding_v3.hand_binding import Candidate, STATE_VERSION, layout_from_candidate
from silent_env.action193 import POLICY_VERSION
from silent_env.interface import InterfaceMismatch

@dataclass(frozen=True)
class Card:
    backing_slot:int
    card_id:int
    upgrades:int

def cards(frame):
    """Resolve the complete two displayed lists, with individual occurrences, from the policy S."""
    if frame.action_version!=POLICY_VERSION or frame.done or len(frame.state.vector)!=3118:
        raise InterfaceMismatch('Expected an active compact A193 decision')
    v=frame.state.vector
    if not frame.state.state_version.startswith('silent-compact-'):
        raise InterfaceMismatch('Unknown compact state version')
    # layout_from_candidate validates per-occurrence selection flags, ranks, counts and active task/input.
    layout=layout_from_candidate(Candidate(STATE_VERSION,v))
    def get(slot):
        h=1253+6*slot; c=322+6*slot
        if (v[h]<=0 or v[c]!=1 or v[c+1:c+3]!=v[h:h+2] or int(v[h])!=v[h] or int(v[h+1])!=v[h+1]):
            raise InterfaceMismatch('Underlying option and hand card differ')
        return Card(slot,int(v[h]),int(v[h+1]))
    return tuple(map(get,layout.remaining)),tuple(map(get,layout.selected))

def check(frame,backend,game,action,*,compare_other):
    """Preserve other comparison fields. Rebuild the HAND display comparison only for a signed-rank task."""
    differences=compare_other(frame,backend,game,action)
    if game.get('screen_type')!='HAND_SELECT':return differences
    v=frame.state.vector
    if v[26] not in (6,9,21,22,28):return differences
    left,picked=cards(frame)
    def pairs(items):return [[backend._source._backend.CARD_IDS[c.card_id-1],c.upgrades] for c in items]
    ss=game['screen_state']
    native=[[ [c['id'],c['upgrades']] for c in ss[k]] for k in ('hand','selected')]
    model=[pairs(left),pairs(picked)]
    result={key:value for key,value in differences.items() if key!='chosen_hand_row'}
    for label,m,r in zip(('remaining_hand','selected_hand'),model,native):
        if m!=r:result[label]={'model':m,'native':r}
    side=idx=None
    if 110<=action<120:side=0;idx=action-110
    elif 179<=action<189:side=1;idx=action-179
    if side is not None:
        m=model[side][idx] if idx<len(model[side]) else None
        r=native[side][idx] if idx<len(native[side]) else None
        if m is None or r is None or m!=r:result['chosen_hand_row']={'model':m,'native':r}
    return result
