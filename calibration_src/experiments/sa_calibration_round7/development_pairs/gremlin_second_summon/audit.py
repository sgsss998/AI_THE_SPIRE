"""Audit original seven positions and compress the four storage entities for every inherited validation."""
from dataclasses import replace
from types import SimpleNamespace
from ...double_split.coordinates import decode,encode
from ...oracles.step_checks import mismatch
from .session import ORDER,SOURCES,GHOSTS,EXPECTED,IDS,EXTENSION

def seven(f):
    v=f.state.vector
    return v[4:9]==(2,20,9,1,4) and v[1770]==7

def rows(v):
    return [v[993+52*i:1045+52*i] for i in range(5)]+[v[EXTENSION:EXTENSION+52],v[EXTENSION+52:EXTENSION+104]]

def fold(f):
    if not seven(f):return f,None
    v=list(f.state.vector);entities=rows(v);moves=list(v[3168:3173])+list(v[EXTENSION+104:EXTENSION+106]);translated={}
    v[993:1253]=[x for i in SOURCES for x in entities[i]]+[0]*52;v[1770]=4
    v[3168:3173]=[moves[i] for i in SOURCES]+[0];v[EXTENSION:EXTENSION+106]=[0]*106
    for a,on in enumerate(f.supported_actions):
        if not on:continue
        addr=decode(a)
        if addr is None:translated[a]=a
        elif addr.target in SOURCES:translated[a]=encode(addr.kind,addr.item,SOURCES.index(addr.target))
    keep=set(translated.values());bits=tuple(a in keep for a in range(len(f.supported_actions)))
    return replace(f,state=replace(f.state,vector=tuple(v)),supported_actions=bits,policy_mask=bits if f.policy_mask is not None else None),translated

def occupants(f):
    v=f.state.vector;entities=rows(v)
    expected=[EXPECTED[0],EXPECTED[1],'SNEAKY_GREMLIN',EXPECTED[2],'FAT_GREMLIN','MAD_GREMLIN',EXPECTED[3]]
    if [x[0] for x in entities]!=[IDS[n]+1 for n in expected]:
        return [mismatch('gremlin_second_summon_roster',expected,[r[0] for r in entities])]
    moves=tuple(v[3168:3173])+tuple(v[EXTENSION+104:EXTENSION+106])
    for i,row in enumerate(entities):
        if not 0<=row[1]<=row[2] or row[2]<=0 or row[4:7]!=(int(row[1]==0),0,int(row[1]>0)):
            return [mismatch('gremlin_body_health','healthy live target or dead retained object',i)]
        if i in GHOSTS and (row[1]!=0 or any(row[6:]) or moves[i]):return [mismatch('gremlin_retired_object','dead and untargetable',i)]
    for a,on in enumerate(f.supported_actions):
        addr=decode(a)
        if on and addr is not None and not entities[addr.target][6]:
            return [mismatch('gremlin_dead_action','only live original positions',a)]
    return []

def for_parent(parent):
    def frame(f):
        if not seven(f):return parent.audit_frame(f)
        errors=occupants(f)
        return errors or parent.audit_frame(fold(f)[0])
    def transition(b,a,n):
        if seven(b) or seven(n):
            for state in (b,n):
                errors=occupants(state) if seven(state) else []
                if errors:return errors
        prev,mapping=fold(b);following,_=fold(n)
        if mapping is not None:
            if a not in mapping:return [mismatch('unsupported_gremlin_target','enabled physical target',a)]
            a=mapping[a]
        return parent.audit_transition(prev,a,following)
    return SimpleNamespace(audit_frame=frame,audit_transition=transition)
