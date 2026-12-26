"""Use archived player room, card and purchase choices to target depth; all fight inputs are newly planned."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
from ...deep.replay import RUNS
from ...episode import option_row,ROOM
from ..endgame_search.late_policy import build
from ..endgame_search.tournament import read,write,follow,replay
from ..box_rewards import with_implant as ed
from ..natural.opening_portfolio import CARD,RELIC
HERE=Path(__file__).resolve().parent
CODES={'MONSTER':'M','ELITE':'E','EVENT':'?','SHOP':'$','REST':'R','TREASURE':'T'}
def normalize(x):return ''.join(c for c in x.upper() if c.isalnum()).split('PLUS')[0]
def decision_history(history):
    acts=[];current=[]
    for row in history['path_taken']:
        if row=='BOSS':
            if current:acts.append(current);current=[]
        else:current.append(row)
    if current:acts.append(current)
    cards={int(x['floor']):normalize(x['picked']) for x in history['card_choices']}
    rests={int(x['floor']):x for x in history['campfire_choices']}
    buys=defaultdict(list)
    for floor,x in zip(history['item_purchase_floors'],history['items_purchased']):buys[int(floor)].append(normalize(x))
    boss=[normalize(x['picked']) for x in history['boss_relics']]
    backup=build('historical');visited=set();once=set()
    def route(f,legal):
        v=f.state.vector;act=int(v[4]);floor=int(v[3]);screen=int(v[6]);page=f.page
        physical=[(a,option_row(v,a)) for a in legal if 110<=a<170]
        if page=='NEOW_OFFERS':
            wanted={'TWO_FIFTY_GOLD':16,'THREE_ENEMY_KILL':10}[history['neow_bonus']]
            for a,r in physical:
                if r and r[0:2]==(9,wanted):return a
        if page=='CARD_REWARD' and floor in cards:
            for a,r in physical:
                if r and r[0]==1 and normalize(CARD[r[1]])==cards[floor]:return a
            if cards[floor]=='SKIP' and 177 in legal:return 177
        if page=='BOSS_RELIC_PICKER' and 0<act<=len(boss):
            for a,r in physical:
                if r and r[0]==2 and normalize(RELIC[r[1]])==boss[act-1]:return a
        if page=='SHOP_ROOM' and floor in buys:
            if floor not in visited and 110 in legal:
                visited.add(floor);return 110
            if 171 in legal:return 171
        if page=='SHOP_SCREEN' and floor in buys:
            for name in buys[floor]:
                if (floor,name) in once:continue
                for a,r in physical:
                    if r and r[0] in (1,2) and normalize((CARD if r[0]==1 else RELIC)[r[1]])==name:
                        once.add((floor,name));return a
            if 178 in legal:return 178
        if screen==7 and floor in rests:
            key={'REST':0,'SMITH':1,'RECALL':2}.get(rests[floor]['key'])
            for a,r in physical:
                if r and r[:2]==(10,key):return a
        if 'GRID' in page and floor in rests:
            wanted=normalize(rests[floor].get('data',''))
            for a,r in physical:
                if r and r[0]==1 and normalize(CARD[r[1]])==wanted:return a
        if screen==5 and 0<act<=len(acts):
            buttons=sorted(a for a in legal if 110<=a<117);cols=[int(v[323+6*j]) for j in range(7) if v[322+6*j]==7 and v[327+6*j]];y=int(v[11])+1;expected=acts[act-1]
            if len(cols)==len(buttons) and buttons and y<len(expected):
                @lru_cache(None)
                def score(x,j):
                    if not 0<=x<7 or j>=min(15,len(expected)):return 0.
                    pos=112+2*(7*j+x);matches=CODES.get(ROOM.get(int(v[pos])))==expected[j];edges=int(v[pos+1])
                    return 5.*matches+.92*max((score(x+d-1,j+1) for d in range(3) if edges&(1<<d)),default=0.)
                return max((score(x,y),-a,a) for x,a in zip(cols,buttons))[2]
        return backup(f,legal)
    return route

def run(name,width):
    record,=RUNS.glob(f'*THE_SILENT/{name}.run');h=json.loads(record.read_text())
    assert h['victory'] and h['floor_reached']==57 and h['ascension_level']==20
    seed=int(h['seed_played'])%(2**64);take=decision_history(h)
    r=follow(seed,-width,0,edition=ed,explicit_actions=[],opening_record={},flavor=62,commit_choices=True,defensive=True,boss_style=6,planned_rooms=take)
    r['independent_replay']=replay(r);r['historical_file']=record.name;r['historical_sha256']=sha256(record.read_bytes()).hexdigest();r['original_java_seed']=h['seed_played'];r['policy']='archived choices with new combat inputs'
    write(HERE/f'{name}-{width}.json',r);print(name,width,r['peak'],r['reason'],r['end']['hp'],r['end']['scene'],len(r['actions']),flush=True)
if __name__=='__main__':
    for width in (90,210):
        for name in ('1716737930','1718091506'):run(name,width)
