"""Buy each formerly omitted relic through the public action and compare both original runs."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import groupby
import gzip
import json

from ..registered_rooms_and_boss_gifts import edition as parent
from experiments.common_relic193.pools import core_pools
from ..registered_shop_acquisitions.cauldron_pairs import canon
from ..registered_random12_boundaries.session import LEAVE
from ..registered_shop_frontiers import source
from . import audit,candidate,controls,original,rules,session

def get(path):
    with gzip.open(path) as f:return json.load(f)

@lru_cache
def native_names():
    return core_pools()[0]

def assets(engine,frame,raw):
    v=frame.state.vector
    assert list(v[:3])==[raw[k] for k in ('hp','max_hp','gold')]
    deck=[(canon(engine._source._backend.CARD_IDS[i-1]),u) for i,u in session.store.stock.deck(v)]
    assert deck==[(canon(k),u) for k,u,_ in raw['deck']]
    owned=[(native_names()[source.store.REL[k]],n) for k,n in session.store.stock.relics(v)]
    wanted=[(k,max(0,n+1)) for k,n in raw['relics']]
    assert owned==wanted,(owned,wanted)
    assert [source.store.POTIONS.get(int(k),'Potion Slot') for k in v[17:17+int(v[16])]]==[r[0] for r in raw['belt']]
    assert session.instant.payment.bank(engine._source._env)==raw['physical']['bank_active']

def trace(index,slot,sound):
    label='TRACE' if sound else 'TRACE_MUTED'
    p=original.HERE/f'{label}_{index}_slot{slot}.json.gz'
    s=get(p)['streams']
    assert s['pitch']==sound
    paths=s['calls']
    a,b,count=rules.presentation(s['before'],sound,index==4177)
    assert (a,b)==tuple(map(int,s['after'])) and count==len(paths)
    assert all(row[-1]=='StoreRelic.purchaseRelic' for row in paths)
    stages=['purchase pitch'] if sound else []
    if index==4177:stages+=['heal sound']+['heal number']*3
    if index==4177:
        for _ in range(18):stages+=['heal position']*2+['heal lines']*5
    stages+=['shop voice','shop message','speech','speech','restock float','restock float']
    mapping={'SoundMaster.play':'purchase pitch','ShopScreen.playBuySfx':'shop voice','ShopScreen.getBuyMsg':'shop message',
             'ShopScreen.createSpeech':'speech','FloatyEffect.<init>':'restock float','HealNumberEffect.<init>':'heal number',
             'HealVerticalLineEffect.<init>':'heal lines'}
    def find(row):
        for name,stage in mapping.items():
            if name in row:return stage
        if 'HealEffect.<init>' in row:return 'heal sound' if 'RandomXS128.nextInt' in row else 'heal position'
        raise ValueError(row)
    assert [find(row) for row in paths]==stages
    return dict(input=source.files.sha(p),draws=count,audible=sound,
                stages=[(key,len(list(g))) for key,g in groupby(stages)])

def one(spec):
    index,slot=spec
    original_row=audit.one(index,slot)
    path=original.HERE/f'PROCESS_{index}_slot{slot}.json.gz'
    doc=get(path)
    old,new=doc['rows'][1:]
    ed=candidate.wrap(parent)
    case=source.files.read(source.HERE/f'CASE_{index}.json')
    e,ss,f=source.replay(ed,case['job'],[])
    for aid in case['prefix']:
        if f.page==LEAVE:f=source.step(ss,f,110)
        f=source.step(ss,f,aid)
    offer=next(r for r in case['missing_physical_offers'] if r['slot']==slot)
    a=offer['public']
    assert f.page=='SHOP_SCREEN' and f.supported_actions[a] and e._inner._commands[a]==(session.OP,slot),(index,slot,f.page,f.action_gaps,a)
    assets(e,f,old)
    def stock(frame,real):
        products=real['shop']['relics']
        offers={r['slot']:r for r in source.store.observe(e,frame)['offers']}
        for j,r in enumerate(products):
            displayed=offers[j+7]
            row=session.store.row_at(frame.state.vector,displayed['public']-110)
            assert tuple(row[:4])==(2,displayed['item'],0,r['price'])
            assert r['id']==native_names()[displayed['name']]
            if displayed['enabled']:
                assert real['choices'][displayed['public']-110]==r['name'].lower()
            else:assert not frame.supported_actions[displayed['public']]
    stock(f,old)
    gaps_before=list(f.action_gaps)
    negative=controls.check(e,slot) if (index,slot) in ((1037,8),(4177,7)) else []
    f=source.step(ss,f,a)
    assert f.page=='SHOP_SCREEN'
    assets(e,f,new)
    stock(f,new)
    missing=[o for o in source.store.observe(e,f)['offers'] if o['enabled'] and not o['visible']]
    tally=e._courier_reward_process.record['courier_relic_sales'][-1]
    assert tally['paid']==original_row['price'] and tally['gold']==new['gold']
    assert tally['next_price']==original_row['next_price'] and tally['draws']==original_row['random_draws']
    s=doc['streams'];ma,mb,count=rules.presentation(s['before'],s['pitch'],original_row['item']=='Pear')
    assert (ma,mb)==tuple(map(int,s['after'])) and count==original_row['random_draws']
    return dict(**original_row,action=a,signature=ed.interface_signature().state_sha256,
                after_gold=int(f.state.vector[2]),gaps_before=gaps_before,gaps_after=list(f.action_gaps),
                real_next_menu=new['choices'],still_missing=missing,simulator_process_receipt=tally,negative_controls=negative)

def run():
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(one,original.cases()))
    traces=[trace(i,j,sound) for i,j in ((1037,8),(4177,7)) for sound in (True,False)]
    source.files.write(original.HERE/'PUBLIC_PAIRS.json',dict(signatures=sorted({r['signature'] for r in rows}),rows=rows,traces=traces))
    print('Paired 17 public sales, 8 stores and 4 independent traces',flush=True)

if __name__=='__main__':run()
