"""Read original shop prices, map destinations and optional decisions from the signed ordinary route."""
from pathlib import Path
from collections import Counter
import gzip,json,sys
from . import arena,cultist_blast
from ...deep_state.natural import run as natural
from ... import campaign
from ...episode import option_row
from experiments.sa_calibration_round3.fresh.replay import norm,model
def sorted_items(entries):return sorted(entries,key=str)
def checks(e,f,game):
    screen=game['screen_type'];ss=game['screen_state'];v=f.state.vector;b=e._source._backend;out={}
    rows=[option_row(v,j) for j in range(110,166)];legal=[j for j,ok in enumerate(f.supported_actions) if ok]
    if screen=='SHOP_SCREEN' and f.page=='SHOP_SCREEN':
        goods=[]
        for c in ss['cards']:goods.append(['card',c['id'],int(c['upgrades']),int(c['price'])])
        for c in ss['relics']:goods.append(['relic',norm(c['name']),int(c['price'])])
        for c in ss['potions']:goods.append(['potion',norm(c['name']),int(c['price'])])
        public=[]
        for r in rows:
            if r[0]==1:public.append(['card',b.CARD_IDS[r[1]-1],r[2],r[3]])
            if r[0]==2:public.append(['relic',norm(b.RELIC_NAMES[r[1]-1]),r[3]])
            if r[0]==3:public.append(['potion',norm(b.POTION_NAMES[r[1]-1]),r[3]])
        out['shop_prices_and_stock']=(sorted_items(goods),sorted_items(public))
        purge=[r[3] for r in rows if r[0]==11]
        if ss.get('purge_available'):out['purge_price']=(ss['purge_cost'],purge[0] if len(purge)==1 else purge)
    if screen=='MAP' and v[6]==5:
        if not ss.get('boss_available'):
            actual=sorted(n['x'] for n in ss['next_nodes']);expected=sorted(r[1] for r in rows if r[0]==7 and r[5])
            out['map_exits']=(actual,expected)
    if screen=='BOSS_REWARD' and v[6]==3 and any(r[0]==2 for r in rows):
        out['boss_relic_order']=([norm(r['name']) for r in ss['relics']],[norm(b.RELIC_NAMES[r[1]-1]) for r in rows if r[0]==2 and r[5]])
    if screen=='REST' and v[6]==7 and not ss.get('has_rested'):
        types=('rest','smith','recall','lift','dig','toke')
        actual=[s.lower() for s in ss['rest_options']]
        public=[types[r[1]] for j,r in enumerate(rows) if r[0]==10 and 0<=r[1]<len(types) and 110+j in legal]
        if public:out['rest_actions']=(sorted(actual),sorted(public))
    if screen=='EVENT' and v[6]==1 and any(r[0]==8 for r in rows):
        actual=[z['choice_index'] for z in ss.get('options',[]) if not z['disabled']]
        public=[r[1] for j,r in enumerate(rows) if r[0]==8 and 110+j in legal]
        if actual and public:out['event_options']=(sorted(actual),sorted(public))
    return out
def run(src,tag):
    q=campaign.read(arena.HERE/src);sname=f"original-inputs-{q['seed']}-{tag}.jsonl.raw.gz";raw=arena.HERE/sname
    e=cultist_blast.make_engine();s=cultist_blast.make_session(e);f=s.reset(q['seed'],ascension=20,final_act=True);step=0
    groups=Counter();first={};points=[]
    with gzip.open(raw,'rt') as stream:
        for line in stream:
            r=json.loads(line);idx=r['step'];g=r['source']['game_state']
            while step<idx:f=natural.step(s,f,q['actions'][step]);step+=1
            for field,(actual,projected) in checks(e,f,g).items():
                groups[field]+=1
                if actual!=projected:
                    case=dict(index=idx,floor=g['floor'],field=field,actual=actual,projection=projected,original_options=g.get('choice_list'),scene=f.page)
                    first.setdefault(field,case);points.append(case)
    arena.write(arena.HERE/f'BOARD_FIELDS_{tag}.json',dict(source=src,native_record=sname,sha256=campaign.sha(raw),groups=dict(groups),first=first,points=points))
    print(groups,{k:c['index'] for k,c in first.items()},flush=True)
if __name__=='__main__':run(*sys.argv[1:])
