"""Accept the simulator's intrinsic unplayable-curse sentinel while preserving the frozen audit."""
from dataclasses import replace
from . import audit as parent
CURSES={parent.ENUM['CardId'][k]+1 for k in ('ASCENDERS_BANE','CLUMSY','DECAY','DOUBT','INJURY','NORMALITY','PAIN','PARASITE','REGRET','SHAME','WRITHE','NECRONOMICURSE','CURSE_OF_THE_BELL')}
audit_transition=parent.audit_transition
def audit_frame(frame,offset=3173):
    v=frame.state.vector
    if len(v)!=offset+150:return parent.audit_frame(frame,offset)
    fields=None
    for i in range(offset+50,offset+150,10):
        if v[i] in CURSES and v[i+3]==-3 and type(v[i+3]) is int:
            if fields is None:fields=list(v)
            fields[i+3]=-2
            if v[i+4]==-3 and type(v[i+4]) is int:fields[i+4]=-2
    checked=frame if fields is None else replace(frame,state=replace(frame.state,vector=tuple(fields)))
    return parent.audit_frame(checked,offset)
