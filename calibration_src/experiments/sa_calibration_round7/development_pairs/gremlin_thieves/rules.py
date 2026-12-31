"""Original combat effects required for the supported thief and gremlin death boundaries."""

from ...ordinary_pairs import horn_shuffle
from ...death_family import session as battle

CARDS=battle.schema()['enums']['CardId']
PLAYER=next(b for b in battle.schema()['base_blocks'] if b['name']=='player')
FIELD={v['name']:PLAYER['offset']+i for i,v in enumerate(PLAYER['fields'])}
THIEVES=battle.THIEVES
GREMLINS={'SNEAKY_GREMLIN','MAD_GREMLIN','SHIELD_GREMLIN','FAT_GREMLIN','GREMLIN_WIZARD'}
def powers(before,after,updates):
    expected={**before,**updates}
    return {k:v for k,v in expected.items() if v}==after

def single_spent(before,after,action,slot,card_id):
    v,b=before.frame.state.vector,after.frame.state.vector
    hand,discard,draw,exhaust,rest=before.cards
    if not 0<=slot<len(hand):return None
    chosen=hand[slot]
    if (chosen[0]!=CARDS[card_id]+1 or chosen[5] or chosen[4]<0 or
            after.cards!=(hand[:slot]+hand[slot+1:],discard+(chosen,),draw,exhaust,rest) or
            v[:3]!=b[:3] or v[902]!=b[902] or b[901]!=v[901]-chosen[4] or b[900]!=v[900]):
        return None
    return chosen

def theft_explosion(before,after,action):
    old,new=before.actors,after.actors
    if len(old)!=2 or set(m['id'] for m in old)!=THIEVES or not 10<=action<30:return False
    target,slot=divmod(action-10,10)
    card=single_spent(before,after,action,slot,'SNEAKY_STRIKE')
    if card is None:return False
    first,other=old[target],old[1-target];dead,live=new[target],new[1-target]
    v=before.frame.state.vector
    if any(v[FIELD['status_'+k]] for k in ('weak','double_damage')):return False
    damage=max(0,(16 if card[2] else 12)+v[FIELD['status_strength']])
    stack=first['powers'].get('CORPSE_EXPLOSION',0)
    if (not stack or set(first['powers'])-{'CORPSE_EXPLOSION','POISON','THIEVERY'} or
            set(other['powers'])-{'THIEVERY','POISON'} or
            not 0<first['hp']<=damage-first['block'] or dead['hp'] or not other['hp'] or
            dead['powers']!=first['powers'] or live['powers']!=other['powers']):return False
    blast=first['max']*stack
    return (live['hp']==other['hp']-max(0,blast-other['block'])>0 and live['block']==max(0,other['block']-blast)
            and after.frame.state.vector[17:22]==v[17:22])

def spray(before,after,action):
    if not 0<=action<10 or any(m['id'] not in GREMLINS for m in before.actors):return False
    card=single_spent(before,after,action,action,'DAGGER_SPRAY')
    if card is None:return False
    v=before.frame.state.vector
    if any(v[FIELD['status_'+k]] for k in ('weak','double_damage')):return False
    damage=max(0,(6 if card[2] else 4)+v[FIELD['status_strength']])
    retired_angry=False
    for old,new in zip(before.actors,after.actors):
        hp,block,strength=old['hp'],old['block'],old['powers'].get('STRENGTH',0)
        if set(old['powers'])-{'POISON','ANGRY','STRENGTH'}:return False
        for _ in range(2):
            if hp>0:
                loss=max(0,damage-block);block=max(0,block-damage)
                hp=max(0,hp-loss)
                if loss:strength+=old['powers'].get('ANGRY',0)
        if (new['hp']!=hp or new['block']!=block or
                not powers(old['powers'],new['powers'],dict(STRENGTH=strength))):return False
        if old['hp'] and not hp and old['powers'].get('ANGRY'):retired_angry=True
    return retired_angry

def five_draws(before,after):
    hand,discard,draw,exhaust,limbo=before.cards
    if len(draw)>=5:
        return (after.cards==(tuple(reversed(draw[-5:])),discard+tuple(reversed(hand)),draw[:-5],exhaust,limbo)
                and before.shuffle==after.shuffle)
    if len(discard)+len(hand)<5-len(draw):return False
    shuffled,words=horn_shuffle.deck(discard+tuple(reversed(hand)),before.shuffle)
    take=5-len(draw)
    return (after.shuffle==words and after.cards==(tuple(reversed(draw))+tuple(reversed(shuffled[-take:])),(),
            shuffled[:-take],exhaust,limbo))

def poisoned_turn(before,after,action):
    old,new=before.actors,after.actors
    if action!=170 or any(m['id'] not in GREMLINS for m in old):return False
    v,b=before.frame.state.vector,after.frame.state.vector
    fumes=int(v[FIELD['status_noxious_fumes']])
    if (b[902]!=v[902]+1 or b[FIELD['status_noxious_fumes']]!=fumes or b[1:3]!=v[1:3] or
            b[900] or b[901]!=3+v[FIELD['status_energized']] or not five_draws(before,after)):return False
    retired_angry=False;incoming=0
    for j,(a,z) in enumerate(zip(old,new)):
        toxin=a['powers'].get('POISON',0)
        if set(a['powers'])-{'ANGRY','STRENGTH','POISON'}:return False
        hp=max(0,a['hp']-toxin)
        if z['hp']!=hp:return False
        poison=(max(0,toxin-1)+fumes if hp else max(0,toxin-1)) if a['hp'] else toxin
        if not powers(a['powers'],z['powers'],dict(POISON=poison)):return False
        if hp:
            # Survivors' declared attacks still resolve. A monster that dies to poison does not attack.
            raw=battle.r3.ordinary.rows(v)[j]
            if raw[8]>0:incoming+=raw[8]*raw[9]
        elif a['hp']>0 and a['powers'].get('ANGRY'):retired_angry=True
    return retired_angry and b[0]==v[0]-max(0,incoming-v[900])
