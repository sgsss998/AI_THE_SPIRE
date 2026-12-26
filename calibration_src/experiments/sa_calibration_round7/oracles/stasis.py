"""Check the ownership, signed costs and physical identity of each Bronze Orb's card."""
from dataclasses import replace
from . import physical
from ..death_family.session import MONSTERS


def prefix(f):
    return replace(f,state=replace(f.state,vector=f.state.vector[:3152]))


def audit_frame(frame):
    v=frame.state.vector
    if len(v)!=3168:
        return [physical.mismatch("state_width",3168,len(v))]
    result=physical.audit_frame(prefix(frame))
    refs=set()
    for j,k in enumerate((3152,3160)):
        row=v[k:k+8]
        if not any(row):
            continue
        kind,up,cost,misc,free,base,retain,ref=row
        actor=993+104*j
        if (frame.done or v[4:9]!=(2,20,9,1,7) or v[1045]!=MONSTERS["BRONZE_AUTOMATON"]+1
                or v[actor]!=MONSTERS["BRONZE_ORB"]+1 or v[actor+1]<=0 or not 0<kind<=physical.MAX_CARD_WIRE
                or any(x not in (0,1) for x in (up,free,retain)) or not -128<=cost<=127 or not -128<=base<=127
                or not -32768<=misc<=32767 or not 0<ref<=32768 or ref in refs or any(x!=int(x) for x in row)):
            result.append(physical.mismatch("invalid_bronze_orb_card_"+str(j),"one living orb holds this physical card",row))
        refs.add(ref)
    return result


def audit_transition(before,action,after):
    return physical.audit_transition(prefix(before),action,prefix(after))
