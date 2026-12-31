"""At the next actionable player turn, bind the one small acid slime killed by its own poison."""
from ..registered_round23_corpse_clock import timers as t
from dataclasses import dataclass,fields,replace
from experiments.reward_ui_adapter.model_env import ModelFrame
from ...bonfire_offerings import Session
SMALL=tuple(map(t.wire,('SPIKE_SLIME_S','ACID_SLIME_S','SPIKE_SLIME_S','ACID_SLIME_S','SPIKE_SLIME_S')))
POISON,SHACKLE,STR=(t.battle.STATUS[k] for k in ('POISON','SHACKLED','STRENGTH'))

def observed(e,b,a,n):
    if a!=170 or b.done or n.done or not t.complete(b) or not t.complete(n):return ()
    x,y=b.state.vector,n.state.vector
    if x[3:10]!=y[3:10] or x[8]!=5 or y[902]!=x[902]+1 or n.engine_steps!=b.engine_steps+1:return ()
    left,right=t.actors(x),t.actors(y)
    if t.species(left)!=SMALL or t.species(right)!=SMALL:return ()
    w=t.world(e)
    if not t.ordinary(w) or w['steps']!=n.engine_steps or w['alive']!=1 or not w['undecided'] or w['input']!=1 or w['queue'] or w['card_queue']:return ()
    if [i for i,r in enumerate(left) if r[6]]!=[1,3] or any(t.status(left[i]) or t.status(right[i]) or left[i][:7]!=right[i][:7] for i in (0,2,4)):return ()
    retired=[i for i in (1,3) if not right[i][6]]
    if len(retired)!=1:return ()
    k=retired[0];other=4-k;l,r=left[k],right[k];p,s=l[POISON],l[SHACKLE]
    if not (0<l[1]<=p and p>1 and s>0 and l[STR]==-s and t.status(l)=={POISON:p,SHACKLE:s,STR:-s}):return ()
    if not (r[:7]==(l[0],0,l[2],0,1,0,0) and t.status(r)=={POISON:p-1,SHACKLE:s,STR:-s}):return ()
    if not (left[other][1:3]==right[other][1:3] and right[other][6] and t.status(left[other])=={SHACKLE:s,STR:-s} and not t.status(right[other])):return ()
    m=w['rows'][k]
    if (m['id']!='ACID_SLIME_S' or m['hp'] or m['targetable'] or m['max']!=l[2] or m['powers']!={'POISON':p-1,'SHACKLED':s,'STRENGTH':-s}):return ()
    return tuple((993+52*k+field,int(r[field])) for field in (POISON,SHACKLE,STR))

@dataclass(frozen=True)
class Recorded(ModelFrame):
    slime_source:object=None
    expired_fields:tuple=()
    def __getattr__(self,k):
        if k=='slime_source' or k.startswith('_'):raise AttributeError(k)
        return getattr(self.slime_source,k)

def view(f,cells):
    v=list(f.state.vector)
    for index,prior in cells:
        if v[index]!=prior:raise ValueError('Small slime power no longer matches the physical transition')
        v[index]=0
    return tuple(v)

class Small(Session):
    def __init__(self,delegate,engine):
        super().__init__(delegate,engine)
        self.public=None
    def step(self,action,**kw):
        with self._lock:
            previous=self.public
            after=self.delegate.step(action,**kw)
            return self.project(after,observed(self.engine,previous,action,after))
    def project(self,f,cells=()):
        values={field.name:getattr(f,field.name) for field in fields(ModelFrame)}
        values['state']=replace(f.state,vector=view(f,cells)) if cells else f.state
        self.public=Recorded(**values,slime_source=f,expired_fields=cells)
        return self.public
