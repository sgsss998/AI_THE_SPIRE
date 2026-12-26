from dataclasses import replace
from ..remaining_belt import audit as previous
from ...liquid_memories.single.session import POTION as MEMORY,BARK
from ...shop_range.session import FRUIT
problem=previous.problem

def audit_frame(frame,offset=3173):
    v=frame.state.vector
    if len(v)!=offset+150:return previous.audit_frame(frame,offset)
    clean=list(v);issues=[]
    for i,code in enumerate(v[offset:offset+50]):
        if type(code) is not int or code//6!=MEMORY:continue
        if code%6 or not v[7] or frame.done:issues.append(problem('held_memory_queue_at_'+str(i),'non-targeted discard choice',code))
        clean[offset+i]=0
    return previous.audit_frame(replace(frame,state=replace(frame.state,vector=tuple(clean))),offset)+issues

def audit_transition(before,action,after,offset=3173):
    issues=previous.audit_transition(before,action,after,offset);a,b=before.state.vector,after.state.vector
    if (len(a)!=offset+150 or len(b)!=offset+150 or before.page not in ('DELEGATED','SETUP_HAND') or
        a[905]!=2 or b[905]!=2 or not 70<=action<75):return issues
    slot=action-70;wire=int(a[17+slot])
    if wire not in (MEMORY,FRUIT):return issues
    old=a[offset:offset+50];new=b[offset:offset+50]
    diff=[k for i,k in enumerate(new) if k!=old[i]];want=[6*MEMORY] if wire==MEMORY else []
    if b[17+slot] or diff!=want:issues.append(problem('held_memory_or_fruit_settlement',want,diff))
    if wire==FRUIT:
        delta=10 if BARK in a[32:112:2] else 5
        diffs=[b[k]-a[k] for k in (0,1,898,899)]
        if diffs!=[delta]*4:issues.append(problem('held_fruit_immediate_hp',[delta]*4,diffs))
    return issues
