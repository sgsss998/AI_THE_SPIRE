"""Bidirectional mapping between original unbounded target indices and the occupied model rows."""
from experiments.sa_calibration_round3.fresh.replay import card,hand,norm,select_face
from verify.lightspeed_adapter import monster_id
from ...double_split.coordinates import encode,decode
from ...shop_range.audit import POT
from .session import leader,family

def live_rows(native,frame,engine):
    v=frame.state.vector;actors=(native.get('combat_state') or {}).get('monsters') or []
    if len(actors)<9 or v[1770]!=4 or not leader.encounter(v):return None
    rows=family.r3.ordinary.rows(v)[:4]
    if any(a.get('half_dead') for a in actors):return None
    real=[i for i,a in enumerate(actors) if a.get('current_hp',0)>0 and not a.get('is_gone')]
    model=[i for i,a in enumerate(rows) if a[6]]
    if len(real)!=len(model):return None
    for original,row in zip(real,model,strict=True):
        n=actors[original];r=rows[row]
        if (norm(n.get('id'))!=norm(monster_id(engine._source._backend.MONSTER_NAMES[int(r[0])-1])) or
            (n.get('current_hp'),n.get('max_hp'),n.get('block'))!=tuple(r[1:4])):return None
    return dict(zip(real,model,strict=True))

def retail_action(command,native,frame,engine,*,require_enabled=True):
    binding=live_rows(native,frame,engine)
    if binding is None or not isinstance(command,str):return None
    w=command.lower().split();combat=native['combat_state']
    try:
        if len(w)==3 and w[0]=='play':
            kind='play';item=int(w[1])-1;original=int(w[2]);cards=combat.get('hand',[])
            if item not in range(min(10,len(cards))):return None
            face=card(cards[item]);occurrence=sum(card(c)==face for c in cards[:item]);item=select_face(hand(frame,engine),face,occurrence)
            if item is None:return None
        elif len(w)==4 and w[:2]==['potion','use']:
            kind='potion';item=int(w[2]);original=int(w[3]);belt=native.get('potions',[]);v=frame.state.vector
            if item not in range(min(len(belt),int(v[16]))) or not v[17+item] or norm(belt[item].get('id'))!=norm(POT[int(v[17+item])]):return None
        else:return None
        if original not in binding:return None
        aid=encode(kind,item,binding[original])
    except (ValueError,TypeError,IndexError):return None
    return aid if not require_enabled or frame.supported_actions[aid] else None

def retail_command(a,native,frame,engine):
    addr=decode(a);mapping=live_rows(native,frame,engine)
    if not addr or not mapping or not frame.supported_actions[a]:return None
    target=next((k for k,i in mapping.items() if i==addr.target),None)
    if target is None:return None
    options=([f'potion use {addr.item} {target}'] if addr.kind=='potion' else
             [f'play {i+1} {target}' for i in range(min(10,len(native['combat_state'].get('hand',[]))))])
    matches=[c for c in options if retail_action(c,native,frame,engine)==a]
    return matches[0] if len(matches)==1 else None
