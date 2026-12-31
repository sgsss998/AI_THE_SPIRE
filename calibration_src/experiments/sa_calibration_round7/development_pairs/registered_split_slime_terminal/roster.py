"""Project a witnessed Slime Boss family back onto its original seven permanent positions."""
from dataclasses import dataclass
from ...double_split import session as seven
from ...death_family import session as family

EXTRA=3323
OFFSETS=(993,1045,1097,1149,1201,EXTRA,EXTRA+52)
SPIKE,ACID=seven.first.MEDIUM
LARGE_SPIKE,LARGE_ACID=seven.first.LARGE
BOSS=seven.first.HOUSE.PARENT
FIVE=(SPIKE,LARGE_SPIKE,SPIKE,BOSS,LARGE_ACID)
SEVEN=(SPIKE,LARGE_SPIKE,SPIKE,ACID,BOSS,LARGE_ACID,ACID)
POISON=18
WEAK=23

def rows(vector):
    return tuple(vector[i:i+52] for i in OFFSETS)

def active(frame):
    v=frame.state.vector
    return not frame.done and frame.page=='DELEGATED' and v[4:9]==(1,20,9,1,7) and v[1770] in (5,7)

@dataclass(frozen=True)
class Corpse:
    floor:int
    head:tuple
    powers:tuple
    def matches(self,f):
        if not active(f) or self.floor!=f.state.vector[3]:return False
        q=rows(f.state.vector)
        species=tuple(z[0] for z in q[:int(f.state.vector[1770])])
        return species in (FIVE,SEVEN) and q[2][:7]==self.head and q[2][10:]==self.powers

def new_corpse(e,b,action,n):
    if not (30<=action<40 and active(b) and active(n) and b.engine_steps+1==n.engine_steps):return None
    x,y=b.state.vector,n.state.vector
    if x[3:10]!=y[3:10] or x[1770]!=y[1770] or x[1770]!=5 or b.action_gaps or n.action_gaps:return None
    old,cur=rows(x),rows(y)
    if tuple(z[0] for z in old[:5])!=FIVE or tuple(z[0] for z in cur[:5])!=FIVE:return None
    if not old[2][6] or cur[2][:7]!=(SPIKE,0,old[2][2],0,1,0,0) or old[2][10:]!=cur[2][10:]:return None
    if not (old[2][POISON]>0 and old[2][WEAK]>0) or any(old[2][j] for j in range(10,52) if j not in (POISON,WEAK)):return None
    wire=int(x[1253+6*(action%10)])
    if not wire or e._source._backend.CARD_IDS[wire-1]!='Strike_G':return None
    w=family.r3.ordinary.observer().inspect(e._source._env)
    if (w['physical_order']!=[0,-1,1,-1,2] or w['steps']!=n.engine_steps or w['input']!=1 or w['queue'] or w['card_queue']
            or w['rows'][1]['powers']!={'POISON':old[2][POISON],'WEAK':old[2][WEAK]}):return None
    return Corpse(int(y[3]),cur[2][:7],cur[2][10:])

def last_turn(b,action,n,physical):
    x,y=b.state.vector,n.state.vector
    if not (action==170 and active(b) and n.done and x[1770]==7 and y[1770]==4 and x[0]>0 and y[0]==0
            and b.supported_actions[170] and not any(n.supported_actions) and x[3:10]==y[3:10]
            and b.engine_steps+1==n.engine_steps and x[902]==y[902]):return None
    old=rows(x);storage=seven.first.HOUSE.ROWS(y)
    if tuple(z[0] for z in old)!=SEVEN or tuple(z[0] for z in storage)!=(*seven.MEDIUM,0):return None
    if (tuple(physical['physical_order'])!=seven.ORDER or physical['steps']!=n.engine_steps or physical['input']!=0
            or physical['undecided'] or not physical['turn_ended'] or len(physical['rows'])!=4):return None
    live=(0,3,6)
    if tuple(i for i,r in enumerate(old) if r[6])!=live or [old[i][7] for i in live]!=[6,3,3]:return None
    if not (old[0][8:10]==(0,0) and old[3][9]==old[6][9]==1 and old[3][8]<x[0]+x[900]<=old[3][8]+old[6][8]):return None
    ordered=[]
    for j,k in enumerate(seven.ORDER):
        a=old[j]
        if k<0:
            if a[1]!=0 or a[4:7]!=(1,0,0):return None
            ordered.append(a)
            continue
        r=storage[k];entity=physical['rows'][k]
        if (r[:4]!=(family.MONSTERS[entity['id']]+1,entity['hp'],entity['max'],entity['block']) or
                bool(r[6])!=entity['targetable'] or a[0]!=r[0] or a[2]!=r[2] or a[4:7]!=r[4:7]):return None
        if j in live:
            if not (a[POISON]>0 and r[1]==a[1]-a[POISON]>0 and r[POISON]==a[POISON]-1):return None
            ordered.append(r[:7]+a[7:10]+r[10:])
        else:
            if r[1] or r[3] or any(a[10:]):return None
            ordered.append(r[:7]+a[7:])
    return tuple(ordered)

def project_terminal(before,after,ordered):
    out=list(after.state.vector);out[1770]=7
    for pos,r in zip(OFFSETS,ordered,strict=True):out[pos:pos+52]=r
    old=before.state.vector
    out[3168:3173]=old[3168:3173];out[EXTRA+104:EXTRA+106]=old[EXTRA+104:EXTRA+106]
    return tuple(out)
