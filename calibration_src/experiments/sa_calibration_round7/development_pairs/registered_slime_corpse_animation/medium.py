"""Tie the struck offspring and its sibling to the two real engine slots across the retired parent row."""
from ..registered_louse_strike_clock import edition as louse
t=louse.t
M=t.wire('SPIKE_SLIME_M');L=t.wire('SPIKE_SLIME_L');GROUP=(M,L,M)
def board(f):
    if f.done or not t.complete(f) or f.state.vector[8]!=5:return
    rows=t.actors(f.state.vector)
    if t.species(rows)!=GROUP or rows[1][1] or rows[1][3:7]!=(0,1,0,0) or t.status(rows[1]):return
    return rows

def physical(e,f,public):
    w=t.world(e)
    if (w['steps']!=f.engine_steps or w['physical_order']!=[0,-1,1] or len(w['rows'])!=2 or w['has_horn'] or w['has_specimen']
        or w['input']!=1 or w['queue'] or w['card_queue'] or not w['undecided']):return
    for real,k in zip(w['rows'],(0,2),strict=True):
        r=public[k]
        if real['id']!='SPIKE_SLIME_M' or real['half_dead'] or real['escaping'] or real['will_escape']:return
        if (real['hp'],real['max'],real['block'],real['targetable'])!=(r[1],r[2],r[3],bool(r[6])):return
    return w

def source(e,b,a):
    fallback=louse.rules.source(e,b,a)
    if fallback is not None:return fallback
    rows=board(b)
    if not rows or not 10<=a<20 or not b.supported_actions[a] or not all(rows[i][6] for i in (0,2)):return
    r=rows[0];w=physical(e,b,rows)
    if not w or w['alive']!=2 or t.status(r)!={t.WEAK:r[t.WEAK]} or r[t.WEAK]<=0:return
    hand,discard=t.piles.objects(e._source._env);i=a-10
    if i>=len(hand):return
    h=hand[i]
    if e._source._backend.CARD_IDS[h[0]-1]!='Strike_G' or b.state.vector[1253+6*i]!=h[0]:return
    return 0,t.WEAK,int(r[t.WEAK]),h,discard

def opened(e,b,a,n,src):
    old=board(b)
    if not old:return t.opened(e,b,a,n,src)
    if not src:return
    now=board(n)
    if not now or n.engine_steps!=b.engine_steps+1 or n.state.vector[3:10]!=b.state.vector[3:10] or n.state.vector[902]!=b.state.vector[902]:return
    k,field,stacks,chosen,discard=src
    if k!=0 or field!=t.WEAK or now[1:]!=old[1:] or now[0][:7]!=(M,0,old[0][2],0,1,0,0) or t.status(now[0]) not in ({},{field:stacks}):return
    w=physical(e,n,now)
    if not w or w['alive']!=1 or w['rows'][0]['powers']!={'WEAK':stacks}:return
    _,pile=t.piles.objects(e._source._env)
    if len(pile)!=len(discard)+1 or pile[:-1]!=discard or pile[-1][:2]!=chosen[:2]:return
    if n.supported_actions[223] or any(n.state.vector[t.souls.START:t.souls.START+106]):return
    return t.Clock(k,tuple(now[k][:7]),field,stacks,chosen[1],False)

def following(e,m,b,a,n):
    old=board(b)
    if not old:return t.after_fast_card(e,m,b,a,n)
    if not m or m.phase!='flight' or not 30<=a<40 or not b.supported_actions[a] or n.engine_steps!=b.engine_steps+1:return
    now=board(n);x,y=b.state.vector,n.state.vector
    if not now or m.head!=old[0][:7] or now[0][:7]!=m.head or old[1]!=now[1] or x[3:10]!=y[3:10] or x[902]!=y[902]:return
    card=int(x[1253+6*(a-30)])
    if not card or e._source._backend.CARD_IDS[card-1]!='Strike_G' or any(y[t.souls.START:t.souls.START+106]) or n.supported_actions[223]:return
    if not (old[2][6] and now[2][6] and old[2][2]==now[2][2] and 0<now[2][1]<old[2][1]):return
    w=physical(e,n,now)
    if not w or w['alive']!=1 or w['rows'][0]['powers']!={'WEAK':m.stacks} or t.status(now[0]) not in ({},{t.WEAK:m.stacks}):return
    return m
