from collections import defaultdict
from ...episode import CARD,option_row
PAGE={1:'EVENT',2:'COMBAT_REWARD',3:'BOSS_REWARD',4:'GRID',5:'MAP',6:'CHEST',7:'REST',8:'SHOP_ROOM',10:'CARD_REWARD'}
def archived_rows(record):
    rows=defaultdict(list)
    if record:
        for r in record['receipts']:
            if r['screen'] in PAGE.values():rows[(r['floor'],r['screen'])].append(r['aid'])
    return rows
def choose(frame,legal,script,visits,flavor):
    v=frame.state.vector;page=PAGE.get(int(v[6]));key=(int(v[3]),page);turn=visits[key];visits[key]+=1
    if page=='CARD_REWARD':
        power=('WRAITH_FORM NOXIOUS_FUMES GLASS_KNIFE CORPSE_EXPLOSION DASH BLADE_DANCE '
               'RIDDLE_WITH_HOLES BOUNCING_FLASK FOOTWORK ACCURACY DEADLY_POISON DAGGER_THROW '
               'POISONED_STAB PREDATOR LEG_SWEEP SKEWER CATALYST PIERCING_WAIL BACKFLIP')
        if 20<=flavor<30:
            power=('GLASS_KNIFE BLADE_DANCE DASH PREDATOR DAGGER_THROW FLYING_KNEE BACKSTAB '
                   'FOOTWORK LEG_SWEEP BACKFLIP ACCURACY MASTERFUL_STAB QUICK_SLASH SKEWER NEUTRALIZE')
        elif flavor%2:power='POISONED_STAB NOXIOUS_FUMES BOUNCING_FLASK LEG_SWEEP CATALYST '+power
        scores={name:len(power.split())-power.split().index(name) for name in power.split()}
        def rating(a):
            row=option_row(v,a)
            return scores.get(CARD.get(row[1]),0) if row and row[0]==1 else -1
        return max(legal,key=rating)
    if page in ('EVENT','MAP','REST','CHEST','SHOP_ROOM','GRID') and turn<len(script[key]):
        wanted=script[key][turn]
        if wanted in legal:return wanted
    return None

def later_action(frame,legal,flavor):
    """Look at downstream map paths as a player can. Every selected action still goes through the signed mask."""
    from functools import lru_cache
    from ...episode import ROOM
    from silent_env.observation import schema
    v=frame.state.vector
    if v[6]==3:
        relics={n+1:name for name,n in schema()['enums']['RelicId'].items()}
        by_name={}
        for a in legal:
            row=option_row(v,a)
            if row and row[0]==2:by_name[relics[row[1]]]=a
        if by_name:
            order=('BLACK_STAR','COFFEE_DRIPPER') if flavor%3==0 else ('COFFEE_DRIPPER','BLACK_STAR')
            for name in order:
                if name in by_name:return by_name[name]
        if 171 in legal:return 171
    if v[4]<2 and flavor<40:return None
    when=PAGE.get(int(v[6]))
    if when=='MAP':
        weights={'ELITE':-80,'MONSTER':-12,'TREASURE':16,'REST':10,'EVENT':2,'SHOP':9}
        if flavor%5 in (1,2):weights.update(EVENT=7,REST=6,SHOP=12)
        if flavor%5 in (3,4):weights.update(EVENT=-4,MONSTER=-6,REST=15)
        @lru_cache(None)
        def route(x,y):
            if not (0<=x<7 and 0<=y<15):return 0
            i=112+2*(y*7+x);room=ROOM.get(int(v[i]));edges=int(v[i+1])
            score=weights.get(room,0)
            return score+.95*max((route(x+k-1,y+1) for k in range(3) if edges&(1<<k)),default=0)
        # S has one route row per physical column, whereas button A110 is the
        # leftmost available node and subsequent buttons advance by candidate rank.
        rows=[v[322+6*x:328+6*x] for x in range(7)]
        columns=[r[1] for r in rows if r[0]==7 and r[5]]
        buttons=sorted(a for a in legal if 110<=a<117)
        options=[]
        if len(columns)==len(buttons):
            for a,x in zip(buttons,columns):
                x=int(x);y=int(v[11])+1
                options.append((route(x,y),x if flavor%2 else -x,a))
        if options:return max(options)[2]
    if when=='REST' and v[0]*3<v[1]*2:
        for a in legal:
            row=option_row(v,a)
            if row and row[0]==10 and row[1]==0:return a
    if when=='SHOP_ROOM' and 171 in legal and flavor%3!=0:return 171
    if when=='COMBAT_REWARD':
        priority=(4,2,3,1) if flavor%2 else (4,3,2,1)
        for kind in priority:
            for a in legal:
                row=option_row(v,a)
                if row and row[0]==kind:return a
        if 171 in legal:return 171
    return None
