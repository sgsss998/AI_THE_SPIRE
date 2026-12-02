"""Bind a real Wheel of Change option, original injury quote and physical potion slot to each public decision."""
import re
from numbers import Integral
from types import SimpleNamespace
from . import session

LABELS=('play','spin','prize?','leave')
PHASES=((0,-1),(0,-1),(1,5),(-1,-1))

def context(snap,frame,engine):
    if frame.page not in session.PAGES or frame.done:return None
    raw=snap['raw'];game=raw['game_state'];screen=game.get('screen_state',{})
    stage=session.PAGES.index(frame.page);label=LABELS[stage];v=frame.state.vector
    if (game.get('screen_type')!='EVENT' or screen.get('event_id')!='Wheel of Change'
            or game.get('choice_list')!=[label] or 'choose' not in raw['available_commands']):return None
    options=screen.get('options',[])
    if len(options)!=1:return None
    option=options[0]
    if (option.get('choice_index')!=0 or option.get('disabled') is not False
            or option.get('label','').lower()!=label):return None
    text=option.get('text','');quote=0
    if stage==2:
        match=re.fullmatch(r'\[Prize\?\] Lose (\d+) HP\.',text,re.IGNORECASE)
        if not match:return None
        quote=int(match[1])
        if quote!=game['max_hp']*15//100 or quote<=0:return None
    elif text.lower()!=('[play]','spin','','[leave]')[stage]:return None
    if (tuple(game[k] for k in ('current_hp','max_hp','gold','floor','act'))!=v[:5]
            or v[6]!=1 or v[9]!=session.wheel.wheel.WHEEL or v[2968:2972]!=(2,stage,int(stage==2),quote)
            or engine._raw is not engine._source._current or engine._raw.engine_steps!=frame.engine_steps
            or tuple(session.wheel.probe().phase(engine._source._env))!=PHASES[stage]):return None
    binding=('choose_map_node',86) if stage==3 else ('choose_event_option',81)
    if not any((b.policy_id,b.operation,b.simulator_id)==(110,*binding) for b in engine._raw.bindings):return None
    belt=game.get('potions',[])
    if len(belt)!=int(v[16]) or len(belt)!=2:return None
    result={110:('choose 0',dict(label=label,original_option=0,native_text=text,damage_quote=quote,
                                 physical_phase=list(PHASES[stage]),hp=int(v[0]),stage=stage))}
    for slot,p in enumerate(belt):
        if (p.get('id')!=('LiquidMemories' if v[17+slot]==session.LIQUID else 'Potion Slot')
                or v[17+slot] not in (0,session.LIQUID) or p.get('can_use') is not False
                or p.get('can_discard') is not bool(v[17+slot])):return None
        if p['can_discard']:
            if ('potion' not in raw['available_commands']
                    or not any((b.policy_id,b.simulator_id)==(105+slot,75+slot) for b in engine._raw.bindings)):return None
            result[105+slot]=(f'potion discard {slot}',dict(slot=slot,potion=p['id'],stage=stage,damage_quote=quote))
    return result

def wrap(parent):
    def forward(row,f,e):
        if f.page not in session.PAGES:return parent.original_action(row,f,e)
        a=row['aid'];choices=context(row['before'],f,e)
        if (not choices or isinstance(a,bool) or not isinstance(a,Integral)
                or a not in choices or row['command']!=choices[a][0]):return None,dict(reason='wheel option, physical stage, quote or potion slot differs')
        return a,choices[a][1]
    def reverse(a,row,f,e):
        if f.page not in session.PAGES:return parent.model_to_original(a,row,f,e)
        choices=context(row['before'],f,e)
        if choices and not isinstance(a,bool) and isinstance(a,Integral) and a in choices and f.supported_actions[a]:
            return choices[a][0]
        return None
    def inspect(f,e,row):
        if f.page not in session.PAGES:return parent.inspect(f,e,row)
        choices=context(row['before'],f,e) or {};native=set(row['legal']);proved=set(choices)
        public={a for a,ok in enumerate(f.supported_actions) if ok}
        return dict(unbound=[dict(retail_action=a,evidence='native wheel input lacks matching page, physical phase, quote or slot') for a in sorted(native-proved)],
            missing=[dict(retail_action=a,model_action=a,evidence=choices[a][1]) for a in sorted(proved-public)],
            unmatched_model_actions=sorted(public-proved),map_return_only_control=False,declared_complete=f.policy_mask is not None,
            wheel_controls=[dict(action=a,original_command=command,**info) for a,(command,info) in sorted(choices.items())])
    return SimpleNamespace(**dict(vars(parent),original_action=forward,model_to_original=reverse,inspect=inspect))
