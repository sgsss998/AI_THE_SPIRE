"""Each newly addressable physical decision leaves a frame-bound receipt in the actual episode row."""
from functools import wraps
from types import SimpleNamespace
from ..double_split.coordinates import decode
from ..episode import fingerprint
from . import geometry

def note(before,aid,after,index):
    shape=geometry.current()
    item=dict(index=index,action=aid,source=fingerprint(before).hex(),after=fingerprint(after).hex())
    addr=decode(aid)
    if addr:
        if not shape.seven or before.state.vector[1770]!=7:raise ValueError('Expanded target used outside the seven-position encounter')
        offset=shape.extra_at+52*(addr.target-5);v=before.state.vector
        if not v[offset+6] or v[offset+1]<=0:raise ValueError('Expanded target was not alive')
        item.update(operation=addr.kind,target=addr.target,item=addr.item,actor=list(v[offset:offset+7]))
    elif aid==223 and shape.actions==224:
        if before.state.vector[-1]<=0:raise ValueError('Wait with no ongoing original smoke escape')
        item.update(operation='wait_escape',ticks=before.state.vector[-1],next_ticks=after.state.vector[-1])
    else:raise ValueError('Action absent from the frozen contract')
    return item
def instrument(play):
    @wraps(play)
    def run(seed,style,cap,module,audit):
        data=[];step=0
        def transition(before,aid,after):
            nonlocal step
            if aid>=193:data.append(note(before,aid,after,step))
            step+=1
            return audit.audit_transition(before,aid,after)
        checked=SimpleNamespace(audit_frame=audit.audit_frame,audit_transition=transition)
        row,trace=play(seed,style,cap,module,checked)
        row['extended_actions']=data
        row['model_interface']=dict(version=geometry.current().version,actions=geometry.current().actions,observation=geometry.current().width)
        return row,trace
    return run
