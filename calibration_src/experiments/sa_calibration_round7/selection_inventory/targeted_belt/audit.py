"""Check physical target and belt identity in the published queued effect."""
from dataclasses import replace
from ..card_potions import audit as parent
from .session import POTIONS
problem=parent.previous.old.problem
WIRES={parent.previous.old.POTIONS[n]+1 for n in POTIONS}

def audit_frame(frame,offset=3173):
    values=frame.state.vector
    if len(values)!=offset+150:return parent.audit_frame(frame,offset)
    changed=list(values);issues=[]
    for i,code in enumerate(values[offset:offset+50]):
        if type(code) is not int or code//6 not in WIRES:continue
        if code%6 not in range(1,6) or not values[7] or frame.done:
            issues.append(problem('targeted_hand_potion_at_'+str(i),'queued physical monster index 1..5',code))
        changed[offset+i]=0
    stripped=replace(frame,state=replace(frame.state,vector=tuple(changed)))
    return parent.audit_frame(stripped,offset)+issues

def audit_transition(before,action,after,offset=3173):
    issues=parent.audit_transition(before,action,after,offset);a,b=before.state.vector,after.state.vector
    if (len(a)!=offset+150 or len(b)!=offset+150 or before.page not in ('DELEGATED','SETUP_HAND') or
        a[905]!=2 or b[905]!=2 or not 75<=action<100):return issues
    target,slot=divmod(action-75,5);wire=int(a[17+slot])
    if wire not in WIRES:return issues
    old=a[offset:offset+50];new=b[offset:offset+50];want=[6*wire+target+1]
    added=[value for j,value in enumerate(new) if value!=old[j]]
    if not a[999+52*target] or b[17+slot] or added!=want:
        issues.append(problem('held_potion_physical_target',want,added))
    return issues
