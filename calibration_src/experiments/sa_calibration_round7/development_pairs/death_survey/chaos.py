"""A known queue of basic attacks/blocks leading to Survivor under Distilled Chaos."""
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL
from ...death_family import session as battle
from ..following_combat.session import CARDS
from ..gremlin_thieves.probe import FIELD

def observed(engine,before,after,a,old,new):
    v,w=before.state.vector,after.state.vector
    if not 70<=a<75 or POT.get(v[17+a-70])!='DISTILLED_CHAOS' or w[17+a-70] or v[:3]!=w[:3] or v[901]!=w[901]:return False
    for i in range(17,22):
        if i!=17+a-70 and v[i]!=w[i]:return False
    n=6 if any(REL.get(x)=='SACRED_BARK' for x in v[32:112:2]) else 3
    hand,discard,draw,*tail=old
    if len(draw)<n or v[FIELD['status_strength']] or v[FIELD['status_weak']] or v[FIELD['status_frail']] or v[FIELD['status_dexterity']]:return False
    played=tuple(reversed(draw[-n:]));survivor=CARDS['SURVIVOR']+1
    cut=next((j for j,c in enumerate(played) if c[0]==survivor),None)
    if cut is None:return False
    prior=played[:cut];remaining=played[cut+1:];block=11 if played[cut][2] else 8;hits=0
    for card in prior:
        if card[0]==CARDS['STRIKE_GREEN']+1:hits+=9 if card[2] else 6
        elif card[0]==CARDS['DEFEND_GREEN']+1:block+=8 if card[2] else 5
        else:return False
    queue=belt.kernel().autoplay(engine._source._env)
    if len(queue)!=len(remaining) or [(int(z[1]),int(z[2])-1) for z in queue]!=[(c[0],c[1]) for c in remaining]:return False
    pre,post=battle.r3.ordinary.rows(v),battle.r3.ordinary.rows(w);living=[i for i,r in enumerate(pre) if r[6]]
    if len(living)!=1:return False
    t=living[0];expected=list(pre[t]);expected[1]-=hits
    return (expected[1]>0 and not pre[t][3] and not pre[t][battle.STATUS['VULNERABLE']] and tuple(expected)==post[t] and
            all(x==y for i,(x,y) in enumerate(zip(pre,post)) if i!=t) and w[900]==v[900]+block and new==(hand,discard+prior,draw[:-n],*tail))
