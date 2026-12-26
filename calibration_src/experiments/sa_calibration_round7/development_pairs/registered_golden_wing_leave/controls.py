"""Compare Golden Wing's original exit menu and the actual two potion slots against their public buttons."""
from numbers import Integral
from types import SimpleNamespace
from . import session

def context(row,f,e):
    snap=row['before']['raw'];g=snap['game_state'];ss=g.get('screen_state',{});v=f.state.vector
    if (f.done or f.page!=session.PAGE or g.get('screen_type')!='EVENT' or ss.get('event_id')!='Golden Wing'
            or g.get('choice_list')!=['leave'] or 'choose' not in snap['available_commands']
            or ss.get('options')!=[dict(choice_index=0,disabled=False,text='[Leave]',label='Leave')]
            or tuple(g[k] for k in ('current_hp','max_hp','gold','floor','act'))!=v[:5]
            or v[6:10]!=(1,0,3,session.WING) or v[2968:2972]!=(2,1,0,0)
            or e._raw is not e._source._current or e._raw.engine_steps!=f.engine_steps
            or e._raw.raw_base[6:10]!=(5,0,3,0)):return None
    result={110:('choose 0',dict(event='Golden Wing',label='Leave',option_index=0))}
    if len(g.get('potions',[]))!=int(v[16]):return None
    for slot,potion in enumerate(g['potions']):
        item=int(v[17+slot]);id=session.POTIONS.get(item,'Potion Slot')
        if potion.get('id')!=id or potion.get('can_use') is not (item in session.effects.base.OUTSIDE) or potion.get('can_discard') is not bool(item):return None
        if item:
            for permitted,action,wire,verb in ((potion['can_use'],70+slot,50+5*slot,'use'),(potion['can_discard'],105+slot,75+slot,'discard')):
                if not permitted:continue
                if 'potion' not in snap['available_commands'] or not any((b.policy_id,b.simulator_id)==(action,wire) for b in e._raw.bindings):return None
                result[action]=(f'potion {verb} {slot}',dict(slot=slot,potion=id,use=verb))
    return result

def wrap(parent):
    def forward(row,f,e):
        if f.page!=session.PAGE:return parent.original_action(row,f,e)
        a=row['aid'];opts=context(row,f,e)
        if (isinstance(a,bool) or not isinstance(a,Integral) or not opts
                or a not in opts or opts[a][0]!=row['command']):return None,dict(reason='Unbound Golden Wing object or option')
        return a,opts[a][1]
    def reverse(a,row,f,e):
        if f.page!=session.PAGE:return parent.model_to_original(a,row,f,e)
        opts=context(row,f,e)
        return opts[a][0] if opts and not isinstance(a,bool) and isinstance(a,Integral) and a in opts and f.supported_actions[a] else None
    def inspect(f,e,row):
        if f.page!=session.PAGE:return parent.inspect(f,e,row)
        choices=context(row,f,e) or {};bound=set(choices);unbound=set(row['legal'])-bound
        public={a for a,b in enumerate(f.supported_actions) if b}
        return dict(unbound=[dict(retail_action=a,evidence='Golden Wing native object missing') for a in sorted(unbound)],
            missing=[dict(retail_action=a,model_action=a,evidence=choices[a][1]) for a in sorted(bound-public)],
            unmatched_model_actions=sorted(public-bound),map_return_only_control=False,declared_complete=f.policy_mask is not None,
            golden_wing_controls=[dict(action=a,command=b,**i) for a,(b,i) in sorted(choices.items())])
    return SimpleNamespace(**dict(vars(parent),original_action=forward,model_to_original=reverse,inspect=inspect))
