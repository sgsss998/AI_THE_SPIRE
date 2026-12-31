"""Retain the original actors when exactly one large child of Slime Boss divides."""
from ...dome import descendants as core
from ...ordinary_pairs import poisoned_boss
from ...shop_range.followup.effects import Sequence
from ..registered_slime_split_family import session as boss
from ...deep_state.historical_routes.current.build_paths.jaws.session import THORNS

ROWS=core.HOUSE.ROWS
BEFORE=(core.LARGE[0],core.HOUSE.INVALID,core.LARGE[1],0,0)
AFTER=((core.MEDIUM[0],core.MEDIUM[0],core.LARGE[1],core.HOUSE.INVALID,0),
       (core.LARGE[0],core.HOUSE.INVALID,core.MEDIUM[1],core.MEDIUM[1],0))
INTENT={n:v+1 for n,v in boss.battle.schema()['enums']['Intent'].items()}
POISON=boss.POISON

def retirement(side,parent,ai):
    if side:
        intent,damage,hits=core.HOUSE.SPLIT_INTENT,0,0
    else:
        # Two newborns roll first, then the retired spiked parent's RollMoveAction runs.
        # Its last actual move is Split, so neither repeat guard blocks its choice.
        stream=Sequence(ai)
        stream.integer(100);stream.integer(100)
        attack=stream.integer(100)<30
        intent,damage,hits=(INTENT['ATTACK_DEBUFF'],18,1) if attack else (INTENT['DEBUFF'],0,0)
    return (parent[0],0,parent[2],0,1,0,0,intent,damage,hits,*([0]*42))

def birth(before,after,action,raw,mark,side,retained):
    a,b=before.state.vector,after.state.vector
    if (not mark or (action!=170 and not (action==172 and retained)) or not before.supported_actions[action]
            or before.engine_steps+1!=after.engine_steps or a[3:10]!=b[3:10] or b[902]!=a[902]+1
            or boss.DOME in a[32:112:2]):return None
    old,new=ROWS(a),ROWS(b)
    i=2*side
    parent,other=old[i],old[2-i]
    if not parent[6] or parent[3] or not other[6] or other[3]:return None
    if tuple(r[0] for r in old)!=BEFORE or tuple(r[0] for r in new)!=AFTER[side]:return None
    size=int(parent[1]-parent[POISON])
    if not 0<size<=parent[2]//2:return None
    name=raw['rows'][i]['move_name']
    if not name.endswith('_SPLIT') and not (parent[1]>parent[2]//2 and parent[POISON]):return None
    if raw['rows'][i]['hp']!=parent[1] or raw['rows'][i]['max']!=parent[2]:return None
    slots=(0,1) if not side else (2,3)
    damage=3*int(boss.HOURGLASS in a[32:112:2])
    fumes=b[poisoned_boss.FUMES]
    if any(new[j][:7]!=(core.MEDIUM[side],size-damage,size,0,0,0,1)
           or new[j][POISON]!=fumes or any(n for k,n in enumerate(new[j][10:],10) if k!=POISON) for j in slots):return None
    other_hp=other[1]-other[POISON]-damage-(a[THORNS]*other[9] if other[8]>0 else 0)
    sibling=new[2-i]
    if other_hp<=0 or sibling[:7]!=(other[0],other_hp,other[2],0,0,0,1) or sibling[POISON]!=max(0,other[POISON]-1)+fumes:return None
    if parent[0]!=core.LARGE[side] or mark[1][:3]!=(core.HOUSE.PARENT,0,150):return None
    return core.Split(side,int(b[3]),size,mark[1],retirement(side,parent,raw['ai']))

def geometry(rows,w,step,side):
    actors=w['rows']
    return (w['steps']==step and tuple(w['physical_order'])==core.ORDERS[side] and len(actors)==4 and
            w['in_battle'] and w['undecided'] and not w['over'] and w['input']==1 and
            not any(w[k] for k in ('queue','card_queue','turn_ended','end_queued')) and
            all((m['hp'],m['max'],m['block'],m['targetable'])==(z[1],z[2],z[3],bool(z[6])) and
                not any(m[k] for k in ('escaping','will_escape','half_dead')) for m,z in zip(actors,rows)))
