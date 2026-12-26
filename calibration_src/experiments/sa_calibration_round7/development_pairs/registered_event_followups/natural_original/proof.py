"""Independent verifier for native full-hand replacement and deselection receipts."""
from uuid import UUID


def checked(row):
    parts=row['command'].split()
    if len(parts)!=4 or parts[0]!='r7hand' or parts[1] not in ('replace','undo'):raise ValueError('not a physical hand operation')
    forward=parts[1]=='replace';slot=int(parts[2]);uid=str(UUID(parts[3]))
    previous=row['before'];after=row['after']
    if previous['session']!=after['session'] or previous['sequence']>=after['sequence']:raise ValueError('stale decision')
    left=previous['raw']['game_state'];right=after['raw']['game_state']
    if any(left[k]!=right[k] for k in ('seed','floor','room_type','current_hp','max_hp','gold','screen_type')) or right['screen_type']!='HAND_SELECT':
        raise ValueError('a different game decision')
    def stacks(g):
        s=g['screen_state']
        if s['max_cards']!=1:raise ValueError('unexpected required number')
        h=[c['uuid'] for c in s['hand']];p=[c['uuid'] for c in s['selected']]
        if len(h+p)!=len(set(h+p)):raise ValueError('duplicate UUID in hand')
        return h,p
    h,s=stacks(left);new_h,new_s=stacks(right)
    if len(s)!=1 or not 0<=slot<len(h if forward else s) or (h if forward else s)[slot]!=uid:raise ValueError('target slot has a different UUID')
    wanted=(h[:slot]+h[slot+1:]+s,[uid]) if forward else (h+s,[])
    if (new_h,new_s)!=wanted:raise ValueError('different physical hand order or selected target')
    witness=row['hand_receipt']
    if witness!=dict(type=parts[1],target_uuid=uid,prior_physical_hand=h,prior_selected=s,physical_hand=new_h,selected=new_s,original_command=row['command']):
        raise ValueError('receipt disagrees with raw game')
    return uid
