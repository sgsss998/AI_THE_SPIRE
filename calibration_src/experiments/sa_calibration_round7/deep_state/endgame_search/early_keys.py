"""Test an alternative policy that seeks the burning elite before Act 3 when health allows."""
from functools import lru_cache
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import late_policy
from ...episode import ROOM,option_row

def choose(f,legal):
    v=f.state.vector;act=int(v[4]);screen=int(v[6]);hp=v[0]/max(1,v[1])
    for a in legal:
        row=option_row(v,a)
        if not row or not row[5]:continue
        if screen==2 and row[:2]==(5,1) and not v[13]:return a
        if screen==2 and row[:2]==(5,2) and not v[14]:return a
        if screen==7 and row[:2]==(10,2) and not v[12] and (hp>=.85 or act==3 and (hp>=.5 or v[11]>=11)):return a
    if screen==6 and not v[14] and 110 in legal:return 110
    if screen!=5 or v[13] or act<1 or act>3 or (act<3 and hp<.56):return None
    y=int(v[11])+1;tx,ty=map(int,v[24:26])
    if not 0<=tx<7 or not y<=ty<15:return None
    buttons=sorted(a for a in legal if 110<=a<117)
    cols=[int(v[323+6*j]) for j in range(7) if v[322+6*j]==7 and v[327+6*j]]
    if len(buttons)!=len(cols):return None
    @lru_cache(None)
    def reachable(x,q):
        if not 0<=x<7:return None
        if q==ty:return 0.0 if x==tx else None
        off=112+2*(7*q+x);room=ROOM.get(int(v[off]));edges=int(v[off+1])
        seen=[n for k in range(3) if edges&(1<<k) and (n:=reachable(x+k-1,q+1)) is not None]
        if not seen:return None
        weights={'MONSTER':3 if act==1 and q<4 else -5,'ELITE':-34,'REST':11,'SHOP':6 if v[2]>=110 else 0,
                 'EVENT':4,'TREASURE':13}
        return weights.get(room,0)+.88*max(seen)
    options=[(n,-a,a) for a,x in zip(buttons,cols) if (n:=reachable(x,y)) is not None]
    return max(options)[2] if options else None

def prefer(fallback):
    def wrapped(f,legal):
        a=choose(f,legal)
        return fallback(f,legal) if a is None and fallback else a
    return wrapped

late=_local_dependencies(late_policy.game,prefer=prefer)
def game(seed,edition,cap=1800,verify=True):
    r=late(seed,edition=edition,cap=cap,verify=verify,collect_keys=True);r['policy']='early_burning_elite';return r
