from dataclasses import replace
from ..targeted_belt import audit as parent
from .session import SINGLE,TARGETS
WIRE={parent.parent.previous.old.POTIONS[k]+1:k for k in SINGLE|TARGETS}
problem=parent.problem

def audit_frame(frame,offset=3173):
    v=frame.state.vector
    if len(v)!=offset+150:return parent.audit_frame(frame,offset)
    stripped=list(v);issues=[]
    for i,code in enumerate(v[offset:offset+50]):
        if type(code) is not int or code//6 not in WIRE:continue
        name=WIRE[code//6];digit=code%6
        if not v[7] or frame.done or (name in SINGLE)!=(digit==0):
            issues.append(problem('hand_potion_kind_at_'+str(i),'target supplied only for aimed potions',code))
        stripped[offset+i]=0
    clean=replace(frame,state=replace(frame.state,vector=tuple(stripped)))
    return parent.audit_frame(clean,offset)+issues

def audit_transition(before,action,after,offset=3173):
    issues=parent.audit_transition(before,action,after,offset);a,b=before.state.vector,after.state.vector
    if (len(a)!=offset+150 or len(b)!=offset+150 or before.page not in ('DELEGATED','SETUP_HAND') or
        a[905]!=2 or b[905]!=2 or not 70<=action<100):return issues
    target,slot=divmod(action-75,5) if action>=75 else (-1,action-70)
    wire=int(a[17+slot]);name=WIRE.get(wire)
    if not name:return issues
    old=a[offset:offset+50];new=b[offset:offset+50];want=[6*wire+target+1]
    added=[v for j,v in enumerate(new) if v!=old[j]]
    if ((name in SINGLE)!=(target==-1) or (target>=0 and not a[999+52*target]) or b[17+slot] or added!=want):
        issues.append(problem('held_potion_effect_binding',want,added))
    return issues
