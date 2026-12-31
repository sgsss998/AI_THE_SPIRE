"""Cross-check held potions against the published queue, enemy, chosen slot and unchanged picker."""
from dataclasses import replace
from types import SimpleNamespace
from ...shop_range.audit import POT
from ...selection_inventory import belt
from . import secret_belt,held
TAG='+secret-and-discard-controls-v1'
QUEUE=3173
def issue(k,a,b):return dict(kind=k,expected=a,actual=b)
def strip(f):
    v=list(f.state.vector)
    for j in range(QUEUE,QUEUE+50):
        if isinstance(v[j],int) and POT.get(v[j]//6) in held.POTIONS:v[j]=0
    return replace(f,state=replace(f.state,vector=tuple(v),state_version=f.state.state_version.removesuffix(TAG)))
def for_parent(parent):
    def frame(f):
        errors=parent.audit_frame(strip(f));v=f.state.vector
        for j,code in enumerate(v[QUEUE:QUEUE+50]):
            if isinstance(code,int) and POT.get(code//6) in held.POTIONS and (code%6 or not v[7] or f.done):
                errors.append(issue('discard_potion_queue_'+str(j),'pure deferred potion during battle',code))
        return errors
    def transition(b,a,n):
        errors=parent.audit_transition(strip(b),a,strip(n))
        v,w=b.state.vector,n.state.vector
        if v[905]!=2 or w[905]!=2 or not 70<=a<110:return errors
        grid=b.page in secret_belt.GRIDS
        if not grid and (b.page!='DELEGATED' or not 70<=a<75 or POT.get(v[17+a-70]) not in held.POTIONS):return errors
        if a>=105:slot=a-105;target=None
        elif a>=75:target,slot=divmod(a-75,5)
        else:target=None;slot=a-70
        wire=int(v[17+slot]);name=POT.get(wire)
        if grid and name not in secret_belt.KNOWN:return errors
        want=[] if a>=105 else [6*wire+(1+target if target is not None else 0)]
        added=[new for old,new in zip(v[QUEUE:QUEUE+50],w[QUEUE:QUEUE+50]) if old!=new]
        if b.page!=n.page or w[17+slot] or added!=want or (a<105 and grid and ((name=='POISON_POTION')!=(target is not None))):
            errors.append(issue('potion_on_pending_card_choice',[b.page,0,want],[n.page,w[17+slot],added]))
        if v[898:1760]!=w[898:1760] or v[2683:2748]!=w[2683:2748]:
            errors.append(issue('potion_moved_a_pending_card','unchanged combat, targets and ranks',a))
        return errors
    return SimpleNamespace(audit_frame=frame,audit_transition=transition)
