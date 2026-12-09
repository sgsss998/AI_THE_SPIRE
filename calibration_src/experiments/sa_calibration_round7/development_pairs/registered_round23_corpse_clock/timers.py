"""Bind the two visible clocks to the killed creature, the cast Strike and its actual discard instance."""
from dataclasses import dataclass
from ...death_family import session as battle
from ..registered_hand_bottle_rules.bark import souls
from ...liquid_memories.single import session as piles

POISON=battle.STATUS['POISON']
WEAK=battle.STATUS['WEAK']
def wire(name):return battle.MONSTERS[name]+1
LOUSE=(wire('GREEN_LOUSE'),wire('RED_LOUSE'))
GREMLINS=tuple(map(wire,('MAD_GREMLIN','SNEAKY_GREMLIN','SNEAKY_GREMLIN','FAT_GREMLIN')))
def actors(v):return tuple(r for r in battle.r3.ordinary.rows(v) if r[0])
def species(rows):return tuple(r[0] for r in rows)
def status(actor):return {i:x for i,x in enumerate(actor) if i>=10 and x}
def complete(f):return f.page=='DELEGATED' and f.state.vector[5:8]==(20,9,1) and not f.action_gaps and f.policy_mask==f.supported_actions
def world(e):return battle.r3.ordinary.observer().inspect(e._source._env)
def ordinary(w):
    return w['physical_order']==list(range(len(w['rows']))) and not any(w[k] for k in ('has_horn','has_specimen')) and all(not any(r[k] for k in ('half_dead','escaping','will_escape')) for r in w['rows'])
@dataclass(frozen=True)
class Clock:
    slot:int
    head:tuple
    field:int
    stacks:int
    card:int
    inherited_flight:bool
    phase:str='flight'
    def at(self):return 993+52*self.slot+self.field
def classify(group,k,actor):
    if (group,k)==(LOUSE,1):return POISON
    if (group,k)==(GREMLINS,2):return WEAK

def source(e,b,a):
    if not (complete(b) and not b.done and 10<=a<60 and b.supported_actions[a]):return
    v=b.state.vector;old=actors(v);k,which=divmod(a-10,10)
    group=species(old)
    if k>=len(old) or not all(r[6] for r in old):return
    field=classify(group,k,old[k])
    if field is None:return
    if status(old[k])!={field:old[k][field]} or old[k][field]<=0 or old[k][1]<=0:return
    hand,discard=piles.objects(e._source._env)
    if not 0<=which<len(hand):return
    chosen=hand[which]
    if e._source._backend.CARD_IDS[chosen[0]-1]!='Strike_G' or v[1253+6*which]!=chosen[0]:return
    w=world(e)
    if not ordinary(w) or w['alive']!=len(old) or w['input']!=1 or w['queue'] or w['card_queue'] or w['steps']!=b.engine_steps:return
    return k,field,int(old[k][field]),chosen,discard

def opened(e,b,a,n,src):
    if src is None or not complete(n) or n.done or n.engine_steps!=b.engine_steps+1:return
    x,y=b.state.vector,n.state.vector;k,field,stacks,chosen,discard=src;old,now=actors(x),actors(y)
    if x[3:10]!=y[3:10] or x[902]!=y[902] or species(old)!=species(now) or now[k][:7]!=(old[k][0],0,old[k][2],0,1,0,0):return
    if any(r!=t for j,(r,t) in enumerate(zip(old,now,strict=True)) if j!=k):return
    if status(now[k]) not in ({},{field:stacks}):return
    w=world(e);m=w['rows'][k]
    if not ordinary(w) or w['steps']!=n.engine_steps or w['alive']!=len(now)-1 or m['targetable'] or m['hp'] or m['max']!=old[k][2]:return
    if w['input']!=1 or not w['undecided'] or w['queue'] or w['card_queue'] or m['powers']!={('WEAK' if field==WEAK else 'POISON'):stacks}:return
    _,current=piles.objects(e._source._env)
    if len(current)!=len(discard)+1 or current[:-1]!=discard or current[-1][1]!=chosen[1] or current[-1][0]!=chosen[0]:return
    existing=souls.decode(y);inherited=existing is not None
    if inherited:
        if existing!=((chosen[1],),-1) or not n.supported_actions[223]:return
    elif existing is not None or n.supported_actions[223] or any(y[souls.START:souls.START+106]):return
    return Clock(k,tuple(now[k][:7]),field,stacks,chosen[1],inherited)

def terminal(e,b,a,n):
    if not (a==170 and not b.done and n.done and complete(b) and complete(n) and b.engine_steps+1==n.engine_steps
            and b.state.vector[0]>0 and n.state.vector[0]==0 and not any(n.supported_actions)):return ()
    x,y=b.state.vector,n.state.vector;left,right=actors(x),actors(y)
    if x[3:10]!=y[3:10] or species(left)!=GREMLINS or species(right)!=GREMLINS or tuple(j for j,r in enumerate(left) if not r[6])!=(1,2):return ()
    w=world(e)
    if not ordinary(w) or w['input']!=0 or w['undecided'] or not w['turn_ended'] or w['steps']!=n.engine_steps:return ()
    changes=[]
    for k in (1,2):
        l,r=left[k],right[k];m=w['rows'][k]
        if (l[:7]!=r[:7] or l[1] or l[3] or l[4:7]!=(1,0,0) or status(l) or
                m['id']!='SNEAKY_GREMLIN' or m['hp'] or m['targetable'] or m['max']!=l[2] or
                status(r)!={WEAK:r[WEAK]} or r[WEAK]<=0 or m['powers']!={'WEAK':r[WEAK]}):return ()
        changes.append((993+52*k+WEAK,int(r[WEAK])))
    return tuple(changes)

def after_fast_card(e,mark,b,a,n):
    """The second card can resolve after the Strike lands and before the death timer expires."""
    if not mark or mark.phase!='flight' or not 0<=a<10 or not complete(n) or n.done or n.engine_steps!=b.engine_steps+1:return
    x,y=b.state.vector,n.state.vector;j=993+52*mark.slot;which=int(x[1253+6*a])
    if (x[3:10]!=y[3:10] or x[902]!=y[902] or which<=0 or y[j:j+7]!=mark.head or
            any(y[souls.START:souls.START+106]) or n.supported_actions[223]):return
    name=e._source._backend.CARD_IDS[which-1]
    if name!=('Noxious Fumes' if mark.field==POISON else 'Defend_G'):return
    actors_now=actors(y);w=world(e);body=w['rows'][mark.slot]
    if not ordinary(w) or not w['undecided'] or w['queue'] or w['card_queue'] or w['steps']!=n.engine_steps or w['alive']!=len(actors_now)-1:return
    if body['targetable'] or body['hp'] or body['powers']!={('POISON' if mark.field==POISON else 'WEAK'):mark.stacks}:return
    if status(actors_now[mark.slot]) not in ({},{mark.field:mark.stacks}):return
    return mark
