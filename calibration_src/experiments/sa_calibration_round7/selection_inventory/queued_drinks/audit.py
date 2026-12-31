"""Validate ordinary non-targeted potion entries without changing the frozen first edition's reader."""
from dataclasses import replace
from .. import audit as old
from .. import audit_costs
from .session import EFFECTS
WIRES={old.POTIONS[k]+1:k for k in EFFECTS}
TWO={'FLEX_POTION','SPEED_POTION'}
def audit_frame(frame,offset=3173):
    v=frame.state.vector
    if len(v)!=offset+150:return old.audit_frame(frame,offset)
    prefix=list(v);issues=[]
    for i,code in enumerate(v[offset:offset+50]):
        if type(code) is not int or code//6 not in WIRES:continue
        name=WIRES[code//6];index=code%6
        if (not v[7] or frame.done or index not in ((0,1) if name in TWO else (0,))):
            issues.append(old.problem('ordinary_hand_potion_effect_at_'+str(i),'queued non-targeted original potion effect',code))
        prefix[offset+i]=0
    normal=replace(frame,state=replace(frame.state,vector=tuple(prefix)))
    return audit_costs.audit_frame(normal,offset)+issues


def audit_transition(before,action,after,offset=3173):
    issues=old.audit_transition(before,action,after,offset);a,b=before.state.vector,after.state.vector
    if (len(a)!=offset+150 or len(b)!=offset+150 or before.page not in ('DELEGATED','SETUP_HAND') or
        a[905]!=2 or b[905]!=2 or not 70<=action<75 or a[17+action-70] not in WIRES):return issues
    wire=int(a[17+action-70]);old_queue=a[offset:offset+50];new=b[offset:offset+50]
    added=[value for j,value in enumerate(new) if value!=old_queue[j]]
    want=[wire*6]+([wire*6+1] if WIRES[wire] in TWO else [])
    if b[17+action-70] or added!=want:issues.append(old.problem('ordinary_held_potion_queue',want,added))
    return issues
