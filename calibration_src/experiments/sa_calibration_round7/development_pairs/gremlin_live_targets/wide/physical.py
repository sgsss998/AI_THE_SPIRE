"""Resolve original actor positions before comparing any fields. Mismatches survive the projection."""
from experiments.sa_calibration_round3.fresh.replay import norm
from verify.lightspeed_adapter import monster_id
from .. import coordinates,session
from ....double_split.coordinates import Input,parse_command as seven_command

NAMES={'gremlinthief','gremlinfat','gremlinwarrior','gremlintsundere','gremlinwizard'}
def many(g):
    actors=(g.get('combat_state') or {}).get('monsters') or []
    return len(actors)>=9 and any(norm(m['id'])=='gremlinleader' for m in actors)

class RosterError(ValueError):pass

def ordinary(actors):
    if (not actors or norm(actors[-1]['id'])!='gremlinleader' or
        any(norm(a.get('id')) not in NAMES for a in actors[:-1]) or any(a.get('half_dead') for a in actors)):
        raise RosterError('Unexpected or reviving actor among the original targets')
    if any(type(a.get('current_hp')) is not int or a.get('current_hp')<0 or a.get('is_gone')!=(a['current_hp']==0) for a in actors):
        raise RosterError('Original target is escaping or its death is not settled')

def positions(game,frame,engine):
    combat=game['combat_state'];actors=combat['monsters'];ordinary(actors)
    w=session.family.r3.ordinary.observer().inspect(engine._source._env)
    if not session.stable(w) or not session.occupied(w) or frame.state.vector[1770]!=4 or not session.leader.encounter(frame.state.vector):
        raise RosterError('Model has an unsettled, foreign or unbound target group')
    order=w['physical_order']
    if len(order)==len(actors):
        indices=[i for i,actor in enumerate(order) if actor>=0]
        if any(not actors[i]['is_gone'] for i,slot in enumerate(order) if slot<0):raise RosterError('Retired position is still effective in the original')
    else:
        # On overflow the kernel removes historical positions, never occupied actors. Resolve unique monotonic assignments.
        if len(order)!=64 or len(actors)<64:raise RosterError('Original and model summon histories have different lengths')
        rows=session.family.r3.ordinary.rows(frame.state.vector)[:4];candidates=[]
        for row in rows:
            name=norm(monster_id(engine._source._backend.MONSTER_NAMES[int(row[0])-1]))
            candidates.append([i for i,a in enumerate(actors) if norm(a['id'])==name and
                               (a['current_hp'],a['max_hp'],a['block'])==tuple(row[1:4]) and a['is_gone']==(not bool(row[6]))])
        assignments=[]
        def visit(j,chosen):
            if len(assignments)>1:return
            if j==4:
                if all(i in chosen or a['is_gone'] for i,a in enumerate(actors)):assignments.append(chosen)
                return
            for i in candidates[j]:
                if not chosen or chosen[-1]<i:visit(j+1,chosen+[i])
        visit(0,[])
        if len(assignments)!=1:raise RosterError('Original target indices after overflow are ambiguous')
        indices=assignments[0]
    return indices

def folded(game,indices):
    cb=game['combat_state'];return dict(game,combat_state=dict(cb,monsters=[cb['monsters'][i] for i in indices]))

def parsed(command):
    old=seven_command(command)
    if old is not None:return old
    if not isinstance(command,str):return None
    w=command.lower().split()
    try:
        if len(w)==3 and w[0]=='play':k='play';item=int(w[1])-1;t=int(w[2]);limit=10
        elif len(w)==4 and w[:2]==['potion','use']:k='potion';item=int(w[2]);t=int(w[3]);limit=5
        else:return None
        if item not in range(limit) or t<0:return None
        return Input(k,item,t)
    except ValueError:return None

def to_model(command,g,frame,engine,*,require_enabled=True):
    try:positions(g,frame,engine)
    except RosterError:return None
    return coordinates.retail_action(command,g,frame,engine,require_enabled=require_enabled)

def to_original(a,g,frame,engine):
    try:positions(g,frame,engine)
    except RosterError:return None
    return coordinates.retail_command(a,g,frame,engine)


def enemy_rows(game,frame,engine):
    indices=positions(game,frame,engine);rows=session.family.r3.ordinary.rows(frame.state.vector)[:4]
    original=[];model=[]
    for idx,r in zip(indices,rows,strict=True):
        m=game['combat_state']['monsters'][idx];original.append((norm(m['id']),m['current_hp'],m['max_hp'],m['block'],not m['is_gone']))
        model.append((norm(monster_id(engine._source._backend.MONSTER_NAMES[int(r[0])-1])),*map(int,r[1:4]),bool(r[6])))
    return dict(original=original,model=model,indices=indices,matched=original==model)
