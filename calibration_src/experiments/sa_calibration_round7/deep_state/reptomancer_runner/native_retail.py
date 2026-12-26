from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...seven_runner import native_retail as parent,native_menu
from ...double_split.coordinates import decode,encode
from ...seven_runner.native_retail import coordinates,wall

def inventory(raw,legacy_rules=None,old_action=None):
    game=raw['game_state'];combat=game.get('combat_state') or {};actors=combat.get('monsters',[])
    ids=[native_menu.normalized(m['id']) for m in actors]
    if 'reptomancer' not in ids:return parent.inventory(raw,legacy_rules,old_action)
    if len(ids) not in (6,7) or ids.count('reptomancer')!=1 or set(ids)-{'dagger','snakedagger','reptomancer'}:
        raise ValueError('Unexpected original Reptomancer group')
    if legacy_rules is None or old_action is None:old_action,legacy_rules,*_=parent.tools()
    live=[i for i,m in enumerate(actors) if m['current_hp']>0 and not m.get('is_gone') and not m.get('half_dead')]
    if not 1<=len(live)<=5:raise ValueError('Unexpected number of live original targets')
    reduced=dict(raw,game_state=dict(game,combat_state=dict(combat,monsters=[actors[i] for i in live])))
    result={}
    for native in legacy_rules(reduced):
        addr=decode(native)
        if not addr:public=native;command=old_action.from_id(native).to_command()
        else:
            target=live[addr.target];public=encode(addr.kind,addr.item,target)
            command=f'play {addr.item+1} {target}' if addr.kind=='play' else f'potion use {addr.item} {target}'
        if public in result:raise ValueError('Original action maps twice')
        result[public]=command
    return result
def actual_seven(game):
    """Wide segment used by the frozen replayer's physical callback check."""
    actors=(game.get('combat_state') or {}).get('monsters',[])
    return len(actors)==7 or len(actors)==6 and any(native_menu.normalized(m['id'])=='reptomancer' for m in actors)

def model_rows(game,f):
    actual=game['combat_state']['monsters']
    if not parent.geometry.current().seven or f.state.vector[1770]!=len(actual):return []
    return coordinates.rows(parent.native_frame(f))[:len(actual)]

def original_action(row,f,engine):
    game=row['before']['raw']['game_state'];cmd=row['command']
    if outside(game):return None,dict(reason='The original encounter has more than seven bodies',count=len(game['combat_state']['monsters']))
    if not actual_seven(game) or len(game['combat_state']['monsters'])==7:return parent.original_action(row,f,engine)
    addr=coordinates.parse_command(cmd)
    if addr is None:return parent.original_action(row,f,engine)
    visible=model_rows(game,f);actors=game['combat_state']['monsters']
    if len(visible)!=len(actors) or addr.target>=len(actors):return None,dict(reason='Physical six-position list does not agree')
    for m,z in zip(actors,visible):
        mid=parent.monster_id(engine._source._backend.MONSTER_NAMES[int(z[0])-1])
        if parent.view.norm(mid)!=parent.view.norm(m['id']) or tuple(z[1:3])!=(m['current_hp'],m['max_hp']):
            return None,dict(reason='Physical monster identity or health does not agree')
    t=addr.target;i=addr.item;z=visible[t];m=actors[t]
    if not z[6] or m.get('is_gone') or m.get('half_dead'):return None,dict(reason='Original target is dead')
    if addr.kind=='play':
        cards=game['combat_state']['hand']
        if i>=len(cards):return None,dict(reason='Original hand slot is empty')
        face=coordinates.card(cards[i])
        i=coordinates.select_face(coordinates.hand(f,engine),face,sum(coordinates.card(c)==face for c in cards[:i]))
        if i is None:return None,dict(reason='Original card occurrence did not match')
    else:
        potions=game['potions']
        if i>=len(potions) or i>=f.state.vector[16] or not f.state.vector[17+i] or parent.view.norm(potions[i]['id'])!=parent.view.norm(coordinates.POT[int(f.state.vector[17+i])]):
            return None,dict(reason='Original belt slot did not match')
    return encode(addr.kind,i,t),dict(native_command=cmd,physical_item=addr.item,physical_monster=t,object_id=m['id'])

def outside(game):
    actors=(game.get('combat_state') or {}).get('monsters',[])
    return len(actors)>7 and any(native_menu.normalized(m['id'])=='reptomancer' for m in actors)

ordinary_inspect=bind(parent.inspect,inventory=inventory,actual_seven=actual_seven,original_action=original_action)
def inspect(f,engine,row):
    game=row['before']['raw']['game_state']
    if outside(game):
        return dict(missing=[],unbound=[dict(reason='Original roster exceeds signed seven slots',actors=len(game['combat_state']['monsters']))],
                    unmatched_model_actions=[],map_return_only_control=False,declared_complete=False,selected_card_native_clicks=[])
    return ordinary_inspect(f,engine,row)

def decoded(game,f,engine):
    if not actual_seven(game) or len(game['combat_state']['monsters'])==7:return parent.decoded(game,f,engine)
    native,model=parent.boss_receipts.decoded(game,f,engine)
    rows=model_rows(game,f)
    if not rows:return native,model
    model['incoming']=[[int(q[8]),int(q[9])] for q in rows]
    for name,live in (('all_living_monster_powers',True),('corpse_powers',False)):
        native[name]=[];model[name]=[]
        for m,q in zip(game['combat_state']['monsters'],rows,strict=True):
            if (m['current_hp']>0 and not m.get('is_gone'))!=live:continue
            pairs=parent.powers(m['powers'],q,0,'monsters')
            native[name].append(pairs['original']);model[name].append(pairs['model'])
    return native,model

def make_comparator(sig):
    compare=parent.make_comparator(sig)
    def check(engine,f,snap):
        differences=compare(engine,f,snap);game=snap['raw']['game_state']
        if not actual_seven(game) or len(game['combat_state']['monsters'])!=6:return differences
        rows=model_rows(game,f)
        if len(rows)!=6:
            differences['six_monster_count']=dict(original=6,model=f.state.vector[1770]);return differences
        source=parent.view.original(snap);registry=engine._source._backend.MONSTER_NAMES
        actors=[[parent.view.norm(parent.monster_id(registry[int(z[0])-1])),*map(int,z[1:4])] for z in rows]
        intents=[[x[0],int(z[7])] for x,z in zip(actors,rows) if z[1]>0 and not z[4]]
        for name,model in (('enemies',actors),('enemy_intents',intents)):
            if name not in source:continue
            if model==source[name]:differences.pop(name,None)
            else:differences[name]=dict(original=source[name],model=model)
        return differences
    return check
