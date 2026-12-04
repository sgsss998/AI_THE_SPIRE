"""Independently verify target-specific queued powers and unchanged hand selection during a potion decision."""
from ...combat_edges.last_stops.choices import session as choices
from ...shop_range.session import POTIONS
FLEX=POTIONS['FLEX_POTION']+1
POISON=POTIONS['POISON_POTION']+1
Q=slice(3173,3223)

def transition(b,a,f):
    if b.page!=choices.HAND_PAGE or b.done or not b.supported_actions[a] or a not in (70,75,80,105):return []
    v,w=b.state.vector,f.state.vector
    if v[17] not in (FLEX,POISON) or len(v)<3223 or not b.policy_mask:return []
    if v[17]==FLEX and a not in (70,105) or v[17]==POISON and a not in (75,80,105):return []
    expected_codes=[] if a==105 else [FLEX*6,FLEX*6+1] if a==70 else [POISON*6+1+(a-75)//5]
    changes=[(x,y) for x,y in zip(v[Q],w[Q]) if x!=y]
    expected={'still_selecting':True,'steps':1,'bottle':0,'codes':expected_codes,'overwritten_queue':False,
              'hand_and_discard_unchanged':True,'enemy_and_player_powers_unchanged':True,'selection_unchanged':True}
    result=dict(still_selecting=f.page==b.page,steps=f.engine_steps-b.engine_steps,bottle=w[17],
        codes=[int(y) for x,y in changes],overwritten_queue=any(x for x,y in changes),
        hand_and_discard_unchanged=v[1253:1697]==w[1253:1697],enemy_and_player_powers_unchanged=v[898:1253]==w[898:1253],
        selection_unchanged=v[26:29]==w[26:29] and v[2683:2748]==w[2683:2748])
    return [] if expected==result else [dict(kind='single_hand_potion_deferred_effect',expected=expected,actual=result)]
