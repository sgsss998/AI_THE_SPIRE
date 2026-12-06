"""Bind Nightmare's displayed hand ranks and its pending physical copy template to the retail game."""
from types import SimpleNamespace
from ..registered_forethought_reselection import controls as keyboard
from ..registered_wing_and_split import run as joint
from .original import HERE
single=keyboard.single

def menu(snap,f,e):
    m=getattr(e,'_remaining_menu',None)
    game=snap['raw']['game_state'];b=game.get('combat_state') or {};ss=game['screen_state']
    if f.page!=single.HAND_PAGE or m is None or m.task!='NIGHTMARE' or game['screen_type']!='HAND_SELECT':return
    raw=e._raw;v=f.state.vector;hand=ss['hand'];selected=ss['selected'];cards=m.objects[0];n=len(cards)
    origin=b.get('card_in_play') or {};budget=m.layout
    if (not budget or raw is not m.raw or raw is not e._source._current or raw.engine_steps!=e._source._env.steps or f.engine_steps!=raw.engine_steps
        or raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or raw.choice_metadata['selection']['task_name']!='NIGHTMARE'
        or m.objects!=single.cards(e) or set(budget.remaining+budget.selected)!=set(range(n)) or len(budget.selected)>1
        or ss['max_cards']!=1 or ss['can_pick_zero'] or origin.get('id')!='Night Terror' or origin.get('upgrades') not in (0,1)
        or not 2<=n<=10 or b['hand']!=hand or len(hand)!=len(budget.remaining) or len(selected)!=len(budget.selected)
        or any(v[17:22]) or any(p['id']!='Potion Slot' for p in game['potions'])
        or [game[k] for k in ('current_hp','max_hp','gold','floor','act')]!=list(v[:5]) or b['turn']!=int(v[902])+1
        or v[2683:2684+n]!=(2,*budget.ranks()) or v[27:29]!=(1,len(selected))):return
    orig=hand+selected;positions=budget.remaining+budget.selected
    if len({x['uuid'] for x in orig})!=n or origin['uuid'] in {x['uuid'] for x in orig} or len({x[1] for x in cards})!=n:return
    names=e._source._backend.CARD_IDS
    for j,c in zip(positions,orig,strict=True):
        row=cards[j]
        if (c['id'],c['upgrades'],c['cost'])!=(names[row[0]-1],row[2],row[4]) or v[325+6*j]!=int(j in budget.selected) or v[1258+6*j]!=int(j in budget.selected):return
    anchor=getattr(e,'_observed_nightmare_hand',None)
    if anchor is None or anchor[0] is not raw:
        if selected or positions!=tuple(range(n)):return
        anchor=raw,origin['uuid'],tuple((c['uuid'],cards[j][1]) for j,c in enumerate(orig))
        e._observed_nightmare_hand=anchor
    if anchor[1]!=origin['uuid'] or any(anchor[2][j]!=(c['uuid'],cards[j][1]) for j,c in zip(positions,orig,strict=True)):return
    table={}
    def add(a,command,j):
        table[a]=(command,dict(binding='Nightmare',physical_slot=j,uuid=anchor[2][j][0],model_instance=cards[j][1],card=names[cards[j][0]-1]))
    cmds=snap['raw']['available_commands']
    if not {'key','click'}<=set(cmds) or ('confirm' in cmds)!=bool(selected) or (not selected and 'choose' not in cmds):return
    for i,j in enumerate(budget.remaining):add(110+i,f'key CARD_{i+1}',j)
    if selected:
        j=budget.selected[0];x,y=keyboard.SETTLED_SELECTED_CENTER
        add(179,f'click left {x} {y} 1',j);add(172,'key CONFIRM',j)
    return table

def pending(game,f,e):
    b=game.get('combat_state') or {};effects=[p for p in b.get('player',{}).get('powers',[]) if p['id']=='Night Terror']
    if not effects or not f.state.vector[7]:return None
    v=f.state.vector;model=[]
    for i in range(4):
        face,up,copies=map(int,v[1741+3*i:1744+3*i])
        if face:model.append((e._source._backend.CARD_IDS[face-1],up,copies,int(v[3648+i])))
    actual=[(p['card']['id'],p['card']['upgrades'],p['amount'],p['card'].get('misc',0)) for p in effects]
    return sum(x[2] for x in actual) if model==actual else None

def reconciled(game,f,e,d):
    if not d:return False
    count=pending(game,f,e)
    return count is not None and dict(d['model'],nightterror=count)==d['original']

def controls(parent):
    def forward(row,f,e):
        a=row['aid'];t=menu(row['before'],f,e)
        if t and a in t and keyboard.check_command(row['before'],a,row['command'],t):return a,t[a][1]
        return parent.original_action(row,f,e)
    def reverse(a,r,f,e):
        t=menu(r['before'],f,e)
        if t and a in t:return t[a][0]
        return parent.model_to_original(a,r,f,e)
    def inspect(f,e,row):
        t=menu(row['before'],f,e)
        if not t:return parent.inspect(f,e,row)
        native=set(row['legal']);public={i for i,on in enumerate(f.supported_actions) if on}
        return dict(unbound=sorted(native-set(t)),missing=sorted(set(t)-public),unmatched_model_actions=sorted(public-set(t)),map_return_only_control=False,
                    declared_complete=f.policy_mask is not None,selected_card_native_clicks=[t[179][1]] if 179 in t else [],
                    nightmare_physical_choices=[dict(a=a,command=cmd,**data) for a,(cmd,data) in t.items()])
    def decoded(game,f,e):
        native,model=parent.decoded(game,f,e);key='all_player_powers'
        if key in native and key in model and reconciled(game,f,e,dict(original=native[key],model=model[key])):
            model=dict(model,all_player_powers=dict(model[key],nightterror=pending(game,f,e)))
        return native,model
    def comparator(sig):
        prev=parent.make_comparator(sig)
        def check(e,f,snap):
            d=prev(e,f,snap)
            if reconciled(snap['raw']['game_state'],f,e,d.get('all_player_powers')):
                return {k:v for k,v in d.items() if k!='all_player_powers'}
            return d
        return check
    return SimpleNamespace(**dict(vars(parent),original_action=forward,model_to_original=reverse,inspect=inspect,decoded=decoded,make_comparator=comparator))

def run():
    p=joint.paired
    p.compare.suite(joint.edition,HERE,(p.wheel,p.forethought,p.bottle,p.elapsed,p.powers.wrap,joint.controls.wrap,controls)).run(30)

if __name__=='__main__':run()
