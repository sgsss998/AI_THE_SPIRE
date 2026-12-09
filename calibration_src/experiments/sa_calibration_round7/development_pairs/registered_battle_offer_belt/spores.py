"""Track a previously live Fungi Beast while its death animation still exposes its powers."""
from dataclasses import dataclass
from experiments.natural_death_parity193.session import FUNGI,VULNERABLE
from ...nested_offers import session as offers

@dataclass(frozen=True)
class Clock:
    floor:int
    slot:int
    head:tuple
    powers:tuple
    settled:bool=False
    def offset(self):return 993+52*self.slot
    def matches(self,f):
        v=f.state.vector;i=self.offset()
        return not f.done and f.page=='DELEGATED' and v[7] and v[3]==self.floor and v[i:i+7]==self.head

def observe(e,b,a,n):
    v,w=b.state.vector,n.state.vector
    if not (10<=a<30 and not b.done and not n.done and b.page==n.page=='DELEGATED' and not b.action_gaps and not n.action_gaps and
            v[905]==w[905]==1 and v[3:10]==w[3:10] and v[7] and v[16]==2 and
            [offers.POT.get(x) for x in v[17:19]]==['SKILL_POTION','COLORLESS_POTION'] and v[17:19]==w[17:19] and
            v[993]==v[1045]==FUNGI and not any(v[1097:1253]) and w[VULNERABLE]==v[VULNERABLE]+2):return None
    card=v[1253+6*(a%10)];slot=a//10-1;i=993+52*slot;other=993+52*(1-slot)
    if (not card or e._source._backend.CARD_IDS[int(card)-1]!='Shiv' or not v[i+6] or not w[other+6] or
        w[i:i+7]!=(FUNGI,0,v[i+2],0,1,0,0) or v[other:other+52]!=w[other:other+52]):return None
    statuses=tuple(v[i+10:i+52])
    if [(j+10,x) for j,x in enumerate(statuses) if x]!=[(23,1),(37,2)] or w[i+10:i+52]!=statuses:return None
    return Clock(int(v[3]),slot,tuple(w[i:i+7]),statuses)

def project(clock,frame,v):
    if not clock or not clock.matches(frame):return v
    i=clock.offset();out=list(v);out[i+10:i+52]=(0,)*42 if clock.settled else clock.powers
    return out

def delta(before,after):
    clock=before.spore_clock
    if (not clock or clock.settled or not after.spore_clock or not after.spore_clock.settled or
        before.offer_parent is not after.offer_parent or before.frame_id==after.frame_id or before.engine_steps!=after.engine_steps):return False
    i=clock.offset()+10;b=before.state.vector;n=after.state.vector
    return b[:i]==n[:i] and b[i+42:]==n[i+42:] and b[i:i+42]==clock.powers and n[i:i+42]==(0,)*42
