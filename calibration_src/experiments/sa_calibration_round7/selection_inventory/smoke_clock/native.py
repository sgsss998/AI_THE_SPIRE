"""Bind automatic escape to a named native input interval without inventing a game command."""
import json
from functools import lru_cache
from .kernel import HERE
from .session import WAIT,INITIAL_TICKS,TAG

@lru_cache(maxsize=1)
def tick_table():
    obj=json.loads((HERE/'ORIGINAL_CLOCK.json').read_text())
    return {(x['float_bits'],x['is_escaping']):INITIAL_TICKS-x['tick'] for x in obj['ticks']}

def remaining(float_bits,is_escaping):
    if type(float_bits) is not int or type(is_escaping) is not bool:return None
    return tick_table().get((float_bits,is_escaping))

def payload(obj):return obj.get('raw',obj) if isinstance(obj,dict) else {}
def location(g):return (g.get('seed'),g.get('act'),g.get('floor'))
def natural_wait(native_before,native_after,public_frame,*,smoke_receipt,intervening_commands=(),clock=None):
    """Return an action-223 receipt, or None. `clock` is {before:{float_bits,is_escaping},after:{...}}."""
    if intervening_commands or not isinstance(smoke_receipt,dict):return None
    f=public_frame
    if (not f.action_version.endswith(TAG) or len(f.supported_actions)!=224 or f.done or not f.supported_actions[WAIT]
        or not f.state.vector[7] or not 1<=f.state.vector[-1]<=INITIAL_TICKS):return None
    before,after=map(payload,(native_before,native_after));gb=before.get('game_state',{});ga=after.get('game_state',{})
    src=payload(smoke_receipt.get('before')).get('game_state',{});dst=payload(smoke_receipt.get('after')).get('game_state',{})
    cmd=smoke_receipt.get('command');parts=cmd.split() if isinstance(cmd,str) else []
    if len(parts) not in (3,4) or parts[:2]!=['potion','use'] or not parts[2].isdecimal():return None
    slot=int(parts[2]);a=src.get('potions',[]);b=dst.get('potions',[])
    if not (0<=slot<len(a)==len(b) and a[slot].get('id')=='SmokeBomb' and b[slot].get('id')=='Potion Slot'):return None
    ids=location(src)
    if None in ids or not (ids==location(dst)==location(gb)==location(ga)) or f.state.vector[3]!=ids[2]:return None
    if src.get('screen_type')!='HAND_SELECT' or src.get('room_phase')!='COMBAT' or gb.get('room_phase')!='COMBAT':return None
    if gb.get('screen_type') not in ('HAND_SELECT','NONE') or ga.get('screen_type')!='COMBAT_REWARD' or ga.get('room_phase')!='COMPLETE':return None
    menu=ga.get('screen_state',{});offers=ga.get('choice_list',[])
    if menu.get('rewards')!=[] or offers!=[] or 'proceed' not in after.get('available_commands',[]) or ga.get('current_hp',0)<=0:return None
    ticks=None
    if clock is not None:
        try: cb,ca=clock['before'],clock['after'];ticks=remaining(cb['float_bits'],cb['is_escaping']);end=remaining(ca['float_bits'],ca['is_escaping'])
        except (KeyError,TypeError):return None
        if not ticks or end!=0:return None
    return dict(action=WAIT,original_inputs=0,source_command=cmd,physical_slot=slot,seed=ids[0],floor=ids[2],
                native_ticks_before=ticks,public_ticks_at_source=f.state.vector[-1],end='empty_combat_reward')
