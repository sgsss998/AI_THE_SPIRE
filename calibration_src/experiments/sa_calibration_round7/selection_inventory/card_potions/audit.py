"""Audit the five deferred original card-potion effects at their physical queue positions."""
from dataclasses import replace
from ..queued_drinks import audit as previous
from .session import POTIONS

WIRES={previous.old.POTIONS[n]+1 for n in POTIONS}


def audit_frame(frame,offset=3173):
    values=frame.state.vector
    if len(values)!=offset+150:return previous.audit_frame(frame,offset)
    changed=list(values);issues=[]
    for i,code in enumerate(values[offset:offset+50]):
        if type(code) is not int or code//6 not in WIRES:continue
        if code%6 or not values[7] or frame.done:
            issues.append(previous.old.problem('card_potion_queue_at_'+str(i),'untargeted original card effect during combat',code))
        changed[offset+i]=0
    stripped=replace(frame,state=replace(frame.state,vector=tuple(changed)))
    return previous.audit_frame(stripped,offset)+issues


def audit_transition(before,action,after,offset=3173):
    issues=previous.audit_transition(before,action,after,offset)
    a,b=before.state.vector,after.state.vector
    if (len(a)!=offset+150 or len(b)!=offset+150 or before.page not in ('DELEGATED','SETUP_HAND') or
        a[905]!=2 or b[905]!=2 or not 70<=action<75 or a[17+action-70] not in WIRES):return issues
    wire=int(a[17+action-70]);old=a[offset:offset+50];new=b[offset:offset+50]
    added=[value for j,value in enumerate(new) if value!=old[j]]
    if b[17+action-70] or added!=[wire*6]:
        issues.append(previous.old.problem('held_card_potion_queue',[wire*6],added))
    return issues
