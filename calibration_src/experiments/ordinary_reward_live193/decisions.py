"""Compare visible battle information, and pick only legal native moves once a route diverges."""
import re
from silent_env.observation import schema

def tag(name):return re.sub('[^A-Z0-9]','',name.upper())
INTENTS={v+1:k for k,v in schema()['enums']['Intent'].items()}

def model_public(engine,f):
    v=f.state.vector
    if v[7]!=1:return None
    backend=engine._source._backend
    return dict(hp=v[0],max_hp=v[1],gold=v[2],floor=v[3],turn=int(v[902])+1,
      energy=v[901],block=v[900],hand=[[backend.CARD_IDS[int(v[k])-1],int(v[k+1]),int(v[k+2])] for k in range(1253,1313,6) if v[k]],
      monsters=[[tag(backend.MONSTER_NAMES[int(v[k])-1]),int(v[k+1]),int(v[k+2]),int(v[k+3]),INTENTS.get(int(v[k+7]),'UNKNOWN')] for k in range(993,1253,52) if v[k]])

def native_public(g):
    cs=g.get('combat_state')
    if cs is None:return None
    return dict(hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],floor=g['floor'],turn=cs['turn'],
        energy=cs['player']['energy'],block=cs['player']['block'],
        hand=[[x['id'],x['upgrades'],x['cost']] for x in cs['hand']],
        monsters=[[tag(x['id']),x['current_hp'],x['max_hp'],x['block'],x['intent']] for x in cs['monsters']])

def verified_unplayable_curse_cost_only(model,native,original_game):
    if model is None or native is None:return False
    a=model['hand'];b=native['hand']
    if len(a)!=len(b) or any(model[k]!=native[k] for k in model if k!='hand'):return False
    for j,(x,y) in enumerate(zip(a,b,strict=True)):
        if x==y:continue
        if not (x==['AscendersBane',0,0] and y==['AscendersBane',0,-2]
                and original_game['combat_state']['hand'][j].get('is_playable') is False):return False
    return True

def combat(raw,action_cls,allowed,*,allow_survivor=True):
    g=raw['game_state'];cs=g['combat_state'];ui=g['screen_type']
    if ui=='HAND_SELECT':
        if 172 in allowed:return 172
        avail=[i for i in allowed if 110<=i<170]
        labels=g['choice_list']
        def discard(i):
            t=labels[i-110].lower()
            return ('ascender' in t,'defend' in t,'survivor' in t,-i)
        return max(avail,key=discard)
    assert ui=='NONE'
    attacks=[];guards=[]
    for a in allowed:
        if not 0<=a<70:continue
        card=cs['hand'][action_cls.from_id(a).card_index]
        if card['type']=='ATTACK':attacks.append((card['cost']==0,card['upgrades'],-a,a))
        elif allow_survivor or card['id']!='Survivor':guards.append((card['id']=='Survivor',card['upgrades'],-a,a))
    if attacks:return max(attacks)[-1]
    if guards:return max(guards)[-1]
    assert 170 in allowed
    return 170

def reward(g,allowed,kind,card_skipped):
    ui=g['screen_type']
    if ui=='CARD_REWARD':
        desired=110 if kind=='whetstone' else 177
        assert desired in allowed
        return desired
    assert ui=='COMBAT_REWARD'
    for i,r in enumerate(g['screen_state']['rewards']):
        k=r['reward_type']
        if k=='CARD' and card_skipped:continue
        if k not in ('GOLD','POTION','CARD'):raise ValueError('Unreviewed ordinary reward: '+k)
        assert 110+i in allowed
        return 110+i
    assert 171 in allowed
    return 171
