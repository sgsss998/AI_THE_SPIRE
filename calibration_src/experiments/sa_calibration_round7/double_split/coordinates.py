"""Physical target addressing for seven-position encounters. Native commands carry the untruncated enemy index."""
from dataclasses import dataclass
from numbers import Integral
from experiments.sa_calibration_round3.fresh.replay import card,hand,norm,select_face
from ..shop_range.audit import POT
from . import session

@dataclass(frozen=True)
class Input:
    kind:str
    item:int
    target:int

def encode(kind,item,target):
    if type(item) is not int or type(target) is not int or target not in range(7):raise ValueError('Invalid physical target')
    if kind=='play' and item in range(10):
        return 10+10*target+item if target<5 else 193+10*(target-5)+item
    if kind=='potion' and item in range(5):
        return 75+5*target+item if target<5 else 213+5*(target-5)+item
    raise ValueError('Invalid targeted hand or belt position')

def decode(a):
    if isinstance(a,bool) or not isinstance(a,Integral):return None
    for start,end,stride,first,kind in ((10,60,10,0,'play'),(75,100,5,0,'potion'),(193,213,10,5,'play'),(213,223,5,5,'potion')):
        if start<=a<end:
            row,item=divmod(int(a)-start,stride);return Input(kind,item,first+row)
    return None

def parse_command(text):
    if not isinstance(text,str):return None
    words=text.lower().split()
    try:
        if len(words)==3 and words[0]=='play':value=Input('play',int(words[1])-1,int(words[2]))
        elif len(words)==4 and words[:2]==['potion','use']:value=Input('potion',int(words[2]),int(words[3]))
        else:return None
        encode(value.kind,value.item,value.target)
    except ValueError:return None
    return value

def rows(f):
    v=f.state.vector
    return [v[993+52*i:1045+52*i] for i in range(5)]+[v[-106:-54],v[-54:-2]]

def retail_action(command,native,frame,engine,*,require_enabled=True):
    """Return a supported policy input only when an original command and the seven original bodies/held item agree."""
    action=parse_command(command);v=frame.state.vector
    if action is None or v[1770]!=7 or len(frame.supported_actions)!=223:return None
    combat=native.get('combat_state') or {};actors=combat.get('monsters') or []
    if len(actors)!=7:return None
    display=rows(frame);schema=engine._source._backend
    from verify.lightspeed_adapter import monster_id
    for real,z in zip(actors,display):
        if norm(real.get('id'))!=norm(monster_id(schema.MONSTER_NAMES[int(z[0])-1])) or (real.get('current_hp'),real.get('max_hp'))!=tuple(z[1:3]):return None
    target=actors[action.target]
    if not display[action.target][6] or target.get('is_gone') or target.get('half_dead'):return None
    i=action.item
    if action.kind=='play':
        cards=combat.get('hand',[])
        if i>=len(cards):return None
        wanted=card(cards[i]);instance=sum(card(c)==wanted for c in cards[:i]);i=select_face(hand(frame,engine),wanted,instance)
        if i is None:return None
    else:
        belt=native.get('potions',[])
        if i>=len(belt) or i>=int(v[16]) or not v[17+i] or norm(belt[i].get('id'))!=norm(POT[int(v[17+i])]):return None
    candidate=encode(action.kind,i,action.target)
    return candidate if not require_enabled or frame.supported_actions[candidate] else None

def retail_command(action_id,native,frame,engine):
    """Find the unique native command selecting the policy's exact actor and card occurrence."""
    addr=decode(action_id)
    if addr is None or not 0<=action_id<len(frame.supported_actions) or not frame.supported_actions[action_id]:return None
    if addr.kind=='potion':
        cmd=f'potion use {addr.item} {addr.target}'
        return cmd if retail_action(cmd,native,frame,engine)==action_id else None
    count=min(len((native.get('combat_state') or {}).get('hand',[])),10)
    commands=[f'play {j+1} {addr.target}' for j in range(count)]
    matches=[cmd for cmd in commands if retail_action(cmd,native,frame,engine)==action_id]
    return matches[0] if len(matches)==1 else None
