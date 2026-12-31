"""Route toward a burning elite and collect the three physical keys for Act 4."""
from functools import lru_cache
from ...episode import option_row,ROOM

def choose(f,legal):
    v=f.state.vector;act=int(v[4]);screen=int(v[6])
    for a in legal:
        row=option_row(v,a)
        if len(row)<6 or not row[5]:continue
        if screen==2 and row[:2]==(5,1) and not v[13]:return a
        if act>=3 and screen==2 and row[:2]==(5,2) and not v[14]:return a
        if screen==7 and row[:2]==(10,2) and not v[12]:
            if v[0]==v[1] or act>=3 and (v[0]>=.55*v[1] or v[11]>=11):return a
    if act!=3:return None
    if screen==6 and not v[14] and 110 in legal:return 110
    if screen!=5 or v[13]:return None
    target_x,target_y=map(int,v[24:26]);y=int(v[11])+1
    if not 0<=target_x<7 or not y<=target_y<15:return None
    buttons=sorted(a for a in legal if 110<=a<117)
    columns=[int(v[323+6*j]) for j in range(7) if v[322+6*j]==7 and v[327+6*j]]
    if len(buttons)!=len(columns):return None
    @lru_cache(None)
    def path(x,row):
        if not 0<=x<7:return None
        if row==target_y:return 0.0 if x==target_x else None
        pos=112+2*(row*7+x);room=ROOM.get(int(v[pos]));edges=int(v[pos+1])
        tails=[score for bit in range(3) if edges&(1<<bit) and (score:=path(x+bit-1,row+1)) is not None]
        if not tails:return None
        weights={'ELITE':-42,'MONSTER':-8,'EVENT':2,'SHOP':4 if v[2]>=100 else 1,
                 'REST':12 if not v[12] or v[0]<.7*v[1] else 6,'TREASURE':15 if not v[14] else 7}
        return weights.get(room,0)+.92*max(tails)
    reachable=[(score,-a,a) for a,x in zip(buttons,columns) if (score:=path(x,y)) is not None]
    return max(reachable)[2] if reachable else None

def prefer(fallback):
    def wrapped(f,legal):
        selected=choose(f,legal)
        return fallback(f,legal) if selected is None and fallback else selected
    return wrapped
