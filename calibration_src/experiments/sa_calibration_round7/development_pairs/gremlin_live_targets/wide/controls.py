"""Keep externally observed commands literal, including original target 8, 10 or 12."""
from types import SimpleNamespace
from ....deep_state.historical_routes.current.build_paths.panache.wide import native_compare as parent
from ....deep_state.reptomancer_runner import native_retail as prior_rosters
from ....double_split.coordinates import decode
from . import physical

def with_game(row,g):
    snap=row['before'];return dict(row,before=dict(snap,raw=dict(snap['raw'],game_state=g)))

def command(kind,item,target):
    return f'play {item+1} {target}' if kind=='play' else f'potion use {item} {target}'

def inventory(raw,legacy=None,actions=None):
    game=raw['game_state'];actors=game['combat_state']['monsters'];physical.ordinary(actors)
    live=[i for i,m in enumerate(actors) if not m['is_gone']]
    if not 1<=len(live)<=4:raise physical.RosterError('Outside live Gremlin Leader capacity')
    if legacy is None or actions is None:actions,legacy,*_=prior_rosters.parent.tools()
    reduced=dict(raw,game_state=physical.folded(game,live));output={}
    for number in legacy(reduced):
        addr=decode(number)
        if addr is None:cmd=actions.from_id(number).to_command()
        else:
            if addr.target>=len(live):raise physical.RosterError('Original rules targeted a non-existent living actor')
            cmd=command(addr.kind,addr.item,live[addr.target])
        if cmd in output.values():raise ValueError('Duplicate original operation')
        output[number]=cmd
    return output

def original_action(row,f,e):
    g=row['before']['raw']['game_state'];cmd=row['command']
    if not physical.many(g):return parent.original_action(row,f,e)
    try:indices=physical.positions(g,f,e)
    except physical.RosterError as exc:return None,dict(reason=str(exc),command=cmd)
    a=physical.parsed(cmd)
    if a is not None:
        result=physical.to_model(cmd,g,f,e,require_enabled=False)
        reverse=None
        if result is not None and f.supported_actions[result]:
            reverse=physical.to_original(result,g,f,e)
            if reverse!=' '.join(cmd.lower().split()):return None,dict(reason='Original physical command did not round trip',command=cmd,reverse=reverse)
        return result,dict(native_command=cmd,original_monster=a.target,physical_map=indices,
                           original_card_or_belt=a.item,model_action=result,reverse=reverse)
    return parent.original_action(with_game(row,physical.folded(g,indices)),f,e)

def inspect(f,e,row):
    raw=row['before']['raw'];g=raw['game_state']
    if not physical.many(g):return parent.inspect(f,e,row)
    problems=[];unbound=[];found=set()
    try:items=inventory(raw)
    except physical.RosterError as exc:items={};unbound.append(dict(reason=str(exc)))
    for number,cmd in items.items():
        a,info=original_action(dict(row,aid=number,command=cmd),f,e)
        if a is None:unbound.append(dict(command=cmd,detail=info))
        elif not f.supported_actions[a]:problems.append(dict(command=cmd,model_action=a))
        else:found.add(a)
    return dict(missing=problems,unbound=unbound,unmatched_model_actions=sorted(i for i,on in enumerate(f.supported_actions) if on and i not in found),
                map_return_only_control=False,declared_complete=f.policy_mask is not None,selected_card_native_clicks=[])

def model_to_original(a,row,f,e):
    if not isinstance(a,int) or isinstance(a,bool) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:return None
    raw=row['before']['raw'];g=raw['game_state']
    if physical.many(g):
        try:items=inventory(raw)
        except physical.RosterError:return None
    elif prior_rosters.actual_seven(g):items=prior_rosters.inventory(raw)
    else:
        actions,_,*_=prior_rosters.parent.tools()
        items={i:actions.from_id(i).to_command() for i in row['legal']}
    matches=[cmd for number,cmd in items.items() if original_action(dict(row,aid=number,command=cmd),f,e)[0]==a]
    return matches[0] if len(matches)==1 else None
