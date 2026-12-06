"""Check original Reptomancer bodies and retain the entire parent clock and inventory audit."""
from dataclasses import replace
from math import isfinite
from types import SimpleNamespace
from ...double_split.coordinates import decode,encode
from ...oracles.step_checks import mismatch
from ...dome.session import DOME
from .session import REPTILE,DAGGER

def bodies(f,start):
    v=f.state.vector
    return [v[993+52*i:1045+52*i] for i in range(5)]+[v[start:start+52],v[start+52:start+104]]

def snake(f,start):
    return not f.done and f.state.vector[4:9]==(3,20,9,1,4) and any(r[0]==REPTILE for r in bodies(f,start))

def geometry(f,start):
    v=f.state.vector;slots=bodies(f,start);n=v[1770];issues=[]
    if n!=int(n) or not 3<=n<=7:return [mismatch('snake_list_length','3 through 7',n)]
    n=int(n);ids=[r[0] for r in slots[:n]]
    if ids.count(REPTILE)!=1 or any(x not in (DAGGER,REPTILE) for x in ids) or n==3 and ids!=[DAGGER,REPTILE,DAGGER]:
        issues.append(mismatch('snake_original_actors','one Reptomancer and her daggers',ids))
    moves=tuple(v[3168:3173])+tuple(v[start+104:start+106])
    for i,r in enumerate(slots):
        if i>=n:
            if any(r) or moves[i]:issues.append(mismatch('snake_unused_position','empty',i))
            continue
        if not all(isfinite(x) for x in r) or not(0<=r[1]<=r[2] and r[2]>0) or r[3]<0 or r[5] or (r[4],r[6])!=(r[1]==0,r[1]>0):
            issues.append(mismatch('snake_body_flags','health and target consistent',i))
        if (not r[6] or DOME not in v[32:112:2]) and moves[i]:
            issues.append(mismatch('snake_hidden_move','zero when dead or without Runic Dome',i))
        elif r[6] and DOME in v[32:112:2] and (moves[i]<=0 or moves[i]!=int(moves[i])):
            issues.append(mismatch('snake_hidden_move','verified pending move',i))
    for a,on in enumerate(f.supported_actions):
        addr=decode(a)
        if on and addr and not slots[addr.target][6]:issues.append(mismatch('snake_dead_target','live physical target',a))
    return issues

def fold(f,start,tag):
    """Retain living targets in original relative order; the explicit seven-body audit checks the omitted corpses."""
    old=lambda s:s.removesuffix(tag)
    stripped=replace(f,state=replace(f.state,state_version=old(f.state.state_version)),action_version=old(f.action_version))
    if not snake(f,start):return stripped,None
    v=list(f.state.vector);rs=bodies(f,start);n=min(7,max(0,int(v[1770])))
    living=[i for i in range(n) if rs[i][6]]
    if len(living)>5:raise ValueError('More than five living monsters')
    keep=sorted(living+[i for i in range(n) if i not in living][:5-len(living)])
    rows=[rs[i] for i in keep]+[(0,)*52]*(5-len(keep))
    v[993:1253]=[x for r in rows for x in r];v[1770]=len(keep)
    moves=tuple(v[3168:3173])+tuple(v[start+104:start+106])
    v[3168:3173]=[moves[i] for i in keep]+[0]*(5-len(keep));v[start:start+106]=[0]*106
    controls={}
    for a,on in enumerate(f.supported_actions):
        if not on:continue
        addr=decode(a)
        if addr is None:controls[a]=a
        elif addr.target in keep:controls[a]=encode(addr.kind,addr.item,keep.index(addr.target))
    mapped=set(controls.values());m=tuple(a in mapped for a in range(len(f.supported_actions)))
    return replace(stripped,state=replace(stripped.state,vector=tuple(v)),supported_actions=m,policy_mask=m if f.policy_mask is not None else None),controls

def for_parent(parent,start,tag):
    def frame(f):
        if not snake(f,start):return parent.audit_frame(fold(f,start,tag)[0])
        if 'reptomancer_retired_history_unverified' in f.action_gaps:
            return [mismatch('snake_history','verified original positions',list(f.action_gaps))]
        found=geometry(f,start)
        if found:return found
        ff,_=fold(f,start,tag)
        return parent.audit_frame(ff)
    def transition(b,a,n):
        if type(a) is not int or not 0<=a<len(b.supported_actions) or not b.supported_actions[a]:
            return [mismatch('snake_unsupported_action','enabled action',a)]
        if snake(b,start) and snake(n,start):
            before,after=bodies(b,start),bodies(n,start)
            old=int(b.state.vector[1770]);new=int(n.state.vector[1770])
            if old>new or new-old>2 or old!=new and a!=170:return [mismatch('snake_spawn_size','one or two new bodies on end turn',(a,old,new))]
            # The original ArrayList keeps every dead body; a spawn only inserts another original object.
            pos=0
            for i in range(min(7,new)):
                x=after[i]
                if pos<old and (before[pos][0],before[pos][2])==(x[0],x[2]) and (before[pos][1] or x[1]==0):pos+=1
            if pos!=old:return [mismatch('snake_retired_body_disappeared','same identities in original order',pos)]
        bf,controls=fold(b,start,tag);nf,_=fold(n,start,tag)
        if controls is not None and a not in controls:return [mismatch('snake_unsupported_target','present original object',a)]
        return parent.audit_transition(bf,a if controls is None else controls[a],nf)
    return SimpleNamespace(audit_frame=frame,audit_transition=transition)
