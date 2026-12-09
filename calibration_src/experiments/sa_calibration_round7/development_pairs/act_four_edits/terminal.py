"""Preserve the fatal announced attack of the last living member of a pincer."""
from dataclasses import replace
from ...terminal_intent.session import ATTACKS,LOSS

def settle(previous,action,after,roster):
    if previous is None or action!=170 or not after.done or previous.done:return after
    old,new=previous.state.vector,after.state.vector
    if (not previous.supported_actions[170] or after.engine_steps!=previous.engine_steps+1 or
        old[0]<=0 or new[0]!=0 or new[31]!=LOSS or any(after.supported_actions) or
        old[3:10]!=new[3:10] or old[4:8]!=(4,20,9,1) or old[902]!=new[902] or
        (old[993],old[1045])!=roster or (new[993],new[1045])!=roster):return after
    living=[k for k in (993,1045) if old[k+1]>0]
    if len(living)!=1:return after
    i=living[0]
    if (new[i+1]<=0 or new[i+2]!=old[i+2] or old[i+4:i+7]!=(0,0,1) or
        new[i+4:i+7]!=(0,0,1) or old[i+7] not in ATTACKS or
        old[i+8]*old[i+9]<old[0]+old[900]):return after
    return replace(after,state=replace(after.state,vector=new[:i+7]+old[i+7:i+10]+new[i+10:]))
