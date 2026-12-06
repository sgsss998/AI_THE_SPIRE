"""Apply prior checks in their original four-storage-row coordinate system, then audit the complete seven-position view."""
from dataclasses import replace
from math import isfinite
from types import SimpleNamespace
from ..oracles import dome
from ..oracles.step_checks import mismatch
from . import session as model
from .coordinates import rows,decode,encode

def seven(f):return f.state.vector[1770]==7
def parent_frame(f):
    v=list(f.state.vector[:-model.SUFFIX]);mask=list(f.supported_actions[:model.OLD])
    if seven(f):
        physical=rows(f);v[993:1253]=[x for q in (0,2,3,6) for x in physical[q]]+[0]*52;v[1770]=4
        moves=list(v[3168:3173])+list(f.state.vector[-2:])
        v[3168:3173]=[moves[q] for q in (0,2,3,6)]+[0]
        mask=[False]*model.OLD
        for a,on in enumerate(f.supported_actions):
            stored=parent_action(f,a)
            if on and stored is not None:mask[stored]=True
    mask=tuple(mask)
    return replace(f,state=replace(f.state,vector=tuple(v),state_version=f.state.state_version.removesuffix(model.TAG)),
                   action_version=f.action_version.removesuffix(model.TAG),supported_actions=mask,
                   policy_mask=None if f.policy_mask is None else mask)

def parent_action(f,a):
    if not seven(f):return a if a<model.OLD else None
    addr=decode(a)
    if addr is None:return a if a<model.OLD else None
    slot=model.ORDER[addr.target]
    return None if slot<0 else encode(addr.kind,addr.item,slot)

def validate_frame(f,base=dome):
    v=f.state.vector;m=f.supported_actions
    if len(m)!=223 or len(v)<3173+106:return [mismatch('seven_dimensions','legacy state + 106, 223 actions',(len(v),len(m)))]
    issues=[]
    if f.policy_mask is not None and f.policy_mask!=m:issues.append(mismatch('seven_mask','complete supported set',f.policy_mask))
    if not seven(f):
        if any(v[-106:]) or any(m[193:]):issues.append(mismatch('inactive_extra_monsters','zero rows, moves and controls',(v[-106:],m[193:])))
    else:
        z=rows(f);want=(model.MEDIUM[0],model.first.LARGE[0],model.MEDIUM[0],model.MEDIUM[2],model.first.HOUSE.PARENT,model.first.LARGE[1],model.MEDIUM[2])
        if (f.done or tuple(v[4:9])!=(1,20,9,1,7) or tuple(q[0] for q in z)!=want):issues.append(mismatch('seven_monster_id_order',want,[q[0] for q in z]))
        for j,q in enumerate(z):
            if (not all(isfinite(x) for x in q) or not (0<=q[1]<=q[2] and q[2]>0) or q[6]!=int(q[1]>0) or j in (1,4,5) and (q[1] or not q[4] or q[6])):
                issues.append(mismatch('seven_monster_'+str(j),'valid body with canonical living or retired marker',q))
        if z[0][2]!=z[2][2] or z[3][2]!=z[6][2]:
            issues.append(mismatch('split_sibling_hp','same maximum HP for both children',[q[2] for q in z]))
        for aid,on in enumerate(m):
            c=decode(aid)
            if on and c is not None and not z[c.target][6]:issues.append(mismatch('dead_target_'+str(aid),'living physical target',c.target))
        for i,move in enumerate(v[-2:],5):
            must=bool(z[i][6]) and model.first.DOME in v[32:112:2]
            if (not must and move or must and not (move==int(move) and 0<move<len(dome.MOVES))):
                issues.append(mismatch('seven_hidden_move_'+str(i),'valid move if Dome and living, otherwise zero',move))
    # Folding also checks the seventh body using the inherited validator.
    try:issues+=base.audit_frame(parent_frame(f))
    except (IndexError,ValueError) as err:issues.append(mismatch('invalid_inherited_frame','valid prior contract',str(err)))
    return issues

def validate_transition(before,action,after,base=dome):
    if type(action) is not int or not 0<=action<223 or not before.supported_actions[action]:
        return [mismatch('unsupported_seven_action','actual enabled input',action)]
    old=parent_action(before,action)
    if old is None:return [mismatch('retired_target','physical card or potion target',action)]
    return base.audit_transition(parent_frame(before),old,parent_frame(after))
def for_parent(base):
    return SimpleNamespace(audit_frame=lambda f:validate_frame(f,base),
                           audit_transition=lambda b,a,n:validate_transition(b,a,n,base))
audit_frame=validate_frame
audit_transition=validate_transition
