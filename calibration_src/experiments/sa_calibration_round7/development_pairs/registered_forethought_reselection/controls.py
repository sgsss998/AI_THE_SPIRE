"""Bidirectional original controls for a single-card Forethought while the remaining and selected lists reorder."""
from numbers import Integral

# Normalized bridge coordinates of the single selected card on the settled 16:9 game screen.
SETTLED_SELECTED_CENTER = (960, 380)
from types import SimpleNamespace
from ...combat_edges.last_stops.choices import session as single

def scope(snap,f,e):
    game=snap['raw']['game_state'];m=getattr(e,'_remaining_menu',None)
    return bool(game['screen_type']=='HAND_SELECT' and f.page==single.HAND_PAGE and not f.done and m is not None
                and m.task=='FORETHOUGHT' and m.layout is not None and not any(f.state.vector[17:22])
                and all(p['id']=='Potion Slot' for p in game.get('potions',())))

def context(snap,f,e):
    game=snap['raw']['game_state'];ss=game['screen_state'];raw=e._raw;m=e._remaining_menu;v=f.state.vector;sel=raw.choice_metadata['selection'];layout=m.layout
    if (raw is not m.raw or raw is not e._source._current or raw.engine_steps!=f.engine_steps or e._source._env.steps!=raw.engine_steps
            or raw.choice_metadata['packet_sha256']!=raw.packet_sha256 or not sel['combat_select_active'] or sel['task_name']!='FORETHOUGHT'
            or sel['multi_task'] or sel['can_pick_any_number'] or sel['can_pick_zero'] or m.objects!=single.cards(e)
            or ss.get('max_cards')!=1 or ss.get('can_pick_zero') is not False):return None
    origin=game['combat_state'].get('card_in_play')
    if not origin or origin.get('id')!='Forethought' or origin.get('upgrades')!=0 or not origin.get('uuid'):return None
    h=m.objects[0];n=len(h);remaining,selected=layout.remaining,layout.selected
    if not (2<=n<=10 and len(selected)<=1 and set(remaining+selected)==set(range(n))
            and v[26:29]==(sel['task_enum'],1,len(selected)) and v[2683:2684+n]==(2,*layout.ranks())
            and [game[k] for k in ('current_hp','max_hp','gold','floor','act')]==list(v[:5])
            and game['combat_state']['turn']==int(v[902])+1):return None
    hand=ss.get('hand',[]);chosen=ss.get('selected',[])
    if (len(hand)!=len(remaining) or len(chosen)!=len(selected) or game['combat_state']['hand']!=hand
            or origin['uuid'] in {x['uuid'] for x in hand+chosen} or len({x['uuid'] for x in hand+chosen})!=n or len({c[1] for c in h})!=n):return None
    ids=e._source._backend.CARD_IDS
    if any((c['id'],c['upgrades'],c['cost'])!=(ids[h[j][0]-1],h[j][2],h[j][4]) for j,c in zip(remaining+selected,hand+chosen,strict=True)):return None
    prev=getattr(e,'_registered_forethought_comparison',None)
    if prev is None or prev[0] is not raw:
        if selected or remaining!=tuple(range(n)):return None
        anchor=tuple((c['uuid'],h[j][1]) for j,c in enumerate(hand))
        e._registered_forethought_comparison=(raw,anchor,origin['uuid'])
    else:
        if prev[2]!=origin['uuid']:return None
        anchor=prev[1]
    if any(anchor[j]!=(c['uuid'],h[j][1]) for j,c in zip(remaining+selected,hand+chosen,strict=True)):return None
    if any(v[325+6*j]!=(j in selected) or v[1258+6*j]!=(j in selected) for j in range(n)):return None
    commands=set(snap['raw']['available_commands'])
    labels=game.get('choice_list')
    if labels is not None and ('choose' not in commands or list(labels)!=[c['name'].lower() for c in hand]):return None
    if not {'key','click'}<=commands or ('confirm' in commands)!=bool(selected) or (not selected and 'choose' not in commands):return None
    operations={110+j:('remaining',j,slot,f'key CARD_{j+1}') for j,slot in enumerate(remaining)}
    if selected:
        slot=selected[0]
        hit=snap.get('forethought_selected_hitbox')
        if hit is not None:
            if (hit.get('uuid')!=anchor[slot][0] or not isinstance(hit.get('center'),(list,tuple))
                    or len(hit['center'])!=2 or any(type(x) is not int for x in hit['center'])):return None
            x,y=hit['center']
        else:x,y=SETTLED_SELECTED_CENTER
        operations[179]=('selected',0,slot,f'click left {x} {y} 1')
        operations[172]=('confirm',0,slot,'key CONFIRM')
    out={}
    for action,(side,rank,slot,cmd) in operations.items():
        out[action]=(cmd,dict(binding='Forethought original object and current hand rank',side=side,display_rank=rank,
                              physical_slot=slot,card=ids[h[slot][0]-1],uuid=anchor[slot][0],model_instance=h[slot][1]))
    return out

def check_command(snap,aid,cmd,mapped):
    expected=mapped[aid][0]
    if cmd==expected:return True
    commands=snap['raw']['available_commands']
    if 110<=aid<120 and 'choose' in commands and cmd==f'choose {aid-110}':return True
    return aid==172 and cmd=='confirm' and 'confirm' in commands

def wrap(parent):
    def forward(row,f,e):
        snap=row['before'];a=row['aid']
        if not scope(snap,f,e):return parent.original_action(row,f,e)
        result=context(snap,f,e)
        if result is None:return None,dict(reason='Forethought object identities or native menu do not match')
        if isinstance(a,bool) or not isinstance(a,Integral) or a not in result or not check_command(snap,a,row.get('command'),result):return None,dict(reason='Unavailable Forethought keyboard input',action=a)
        return a,result[a][1]
    def reverse(a,row,f,e):
        snap=row['before']
        if not scope(snap,f,e):return parent.model_to_original(a,row,f,e)
        result=context(snap,f,e)
        return result[a][0] if result and not isinstance(a,bool) and isinstance(a,Integral) and a in result and f.supported_actions[a] else None
    def inspect(f,e,row):
        snap=row['before']
        if not scope(snap,f,e):return parent.inspect(f,e,row)
        public={a for a,ok in enumerate(f.supported_actions) if ok};native=set(row['legal'])
        result=context(snap,f,e)
        if result is None:return dict(unbound=[dict(retail_action=a,evidence='unbound Forethought occurrence') for a in sorted(native)],missing=[],unmatched_model_actions=sorted(public),map_return_only_control=False,declared_complete=f.policy_mask is not None,selected_card_native_clicks=[])
        proved=set(result);unknown=native-proved
        return dict(unbound=[dict(retail_action=a,evidence='unrecognized physical Forethought input') for a in sorted(unknown)],
            missing=[dict(retail_action=a,model_action=a,evidence=result[a][1]) for a in sorted(proved-public)],unmatched_model_actions=sorted(public-proved),
            map_return_only_control=False,declared_complete=f.policy_mask is not None,selected_card_native_clicks=[result[179][1]] if 179 in result else [],
            original_hand_controls=[dict(action=a,original_command=cmd,**evidence) for a,(cmd,evidence) in sorted(result.items())])
    return SimpleNamespace(**dict(vars(parent),original_action=forward,model_to_original=reverse,inspect=inspect))
