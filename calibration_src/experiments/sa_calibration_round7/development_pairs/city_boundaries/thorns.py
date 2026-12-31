"""Check the exact poison, zero-damage attack, retaliation and Horn draw in the monster turn."""
from ...death_family import session as battle
from ..gremlin_thieves.probe import FIELD
from ..following_combat.session import CARDS

def observed(before, after, dead, old_cards, cards, old_exhaust, exhaust):
    old, new=before.state.vector,after.state.vector
    rows=battle.r3.ordinary.rows
    pre,post=rows(old),rows(new)
    block=FIELD['block']; thorns=old[FIELD['status_thorns']]
    if (thorns<=0 or old[902]+1!=new[902] or old[:4]!=new[:4] or
            old[901]!=0 or new[901]!=3 or new[block]!=0 or
            old[FIELD['status_thorns']]!=new[FIELD['status_thorns']]):return False
    active=[i for i,r in enumerate(pre) if r[6]]
    if len(active)!=2 or dead not in active:return False
    for i in active:
        a,b=pre[i],post[i]
        if a[7:10]!=(1,0,1) or a[3] or a[2]!=b[2] or a[0]!=b[0]:return False
        toxin=a[battle.STATUS['POISON']]
        if a[1]<=toxin or max(0,a[1]-toxin-thorns)!=b[1] or b[battle.STATUS['POISON']]!=max(0,toxin-1):return False
        if i==dead:
            if b[6] or b[1]:return False
        else:
            s=battle.STATUS
            strength=a[s['STRENGTH']]+a[s['SHACKLED']]+a[s['RITUAL']]
            if not b[6] or b[s['SHACKLED']] or b[s['STRENGTH']]!=strength or b[s['RITUAL']]!=a[s['RITUAL']]:return False
    hand,discard,draw,*rest=old_cards
    bane=CARDS['ASCENDERS_BANE']+1;doubt=CARDS['DOUBT']+1
    if len(draw)<6 or len(hand)!=2 or {c[0] for c in hand}!={bane,doubt}:return False
    curse=next(c for c in hand if c[0]==doubt);gone=next(c for c in hand if c[0]==bane)
    return (new[FIELD['status_weak']]==old[FIELD['status_weak']]+1 and
            cards==(tuple(reversed(draw[-6:])),discard+(curse,),draw[:-6],*rest) and
            exhaust==old_exhaust+((gone[0],gone[1],gone[4]),))
