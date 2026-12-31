from dataclasses import replace
from types import SimpleNamespace
from .process import decode

def extend(checks,parent_signature,tag,extended):
    def strip(f):
        return replace(f,state=replace(f.state,state_version=f.state.state_version.removesuffix(tag),vector=f.state.vector[:-9] if extended else f.state.vector),
                       action_version=f.action_version.removesuffix(tag))
    def frame(f):
        reasons=[]
        if extended:
            try:decode(f.state.vector[-9:])
            except (ValueError,TypeError,OverflowError):reasons.append(dict(field='invalid_courier_process',expected='two random words, pitch, or unknown',actual=f.state.vector[-9:]))
        if reasons:return reasons
        return checks.audit_frame(strip(f)) if checks else []
    def transition(b,a,n):
        return checks.audit_transition(strip(b),a,strip(n)) if checks else []
    return SimpleNamespace(audit_frame=frame,audit_transition=transition)
