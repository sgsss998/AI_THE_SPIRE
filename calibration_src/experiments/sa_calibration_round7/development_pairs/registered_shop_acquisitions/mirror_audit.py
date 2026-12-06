"""Verify repeated same-input Mirror decisions and an independent original restocking control."""
from collections import Counter
from pathlib import Path
import gzip
import json
from ...background_native.offscreen_probe import RETAIL
from ..registered_courier_relic_stock.rules import calls
from ..registered_shop_frontiers import sales_audit
from . import original

HERE=original.HERE

def read(p):
    with gzip.open(p) as h:return json.load(h)

def portable(value):
    if isinstance(value,list):return [portable(x) for x in value]
    if isinstance(value,dict):return {k:portable(v) for k,v in value.items() if k!='uuid'}
    return value

def moment(row):
    return dict(page=row['page'],gold=row['gold'],hp=row['hp'],max_hp=row['max_hp'],
                relics=row['relics'],belt=row['belt'],deck=[card[:2] for card in row['deck']],
                shop=portable(row['shop']),choices=row['choices'],seeded_streams=row['physical'])

def verify(case,pick):
    comparisons=[];ref=None
    for run in (1,2):
        source=HERE/f'MIRROR_TRACE_{case}_{pick}_{run}.json.gz'
        store=HERE/f'MIRROR_STOCK_{case}_{pick}_{run}.json.gz'
        a,b=read(source),read(store);m=a['mirror'];shop=b['sale']
        assert a['status']==b['status']=='settled' and a['source']==b['source']==RETAIL
        assert m['acquired']==shop['before'] and m['gain_frame']==30
        names=Counter(next(v for v in x[1:] if not v.startswith(('RandomXS128','MathUtils'))) for x in m['stack_trace'])
        draws=calls(m['before'],m['acquired'])
        assert draws==len(m['stack_trace']) and calls(m['before'],m['after_copy_queued'])==600
        assert names['CardPoofParticle.<init>']==600 and names['Soul.setSharedVariables']==4
        assert m['uid']==a['rows'][2]['shop']['cards'][pick]['uuid']
        assert a['rows'][3]['deck'][:-1]==a['rows'][2]['deck']
        assert a['rows'][3]['deck'][-1][0]==m['card']
        assert all(a['rows'][3]['deck'][-1][2]!=c[2] for c in a['rows'][2]['deck'])
        before,after=b['rows'][1:3]
        sales_audit.commands(before);sales_audit.commands(after)
        assert shop['id']==before['shop']['cards'][0]['id']=='Skewer'
        assert before['gold']==178 and shop['paid']==71 and after['gold']==116
        assert after['deck']==before['deck']+[['Skewer',0,before['shop']['cards'][0]['uuid']]]
        assert after['shop']['cards'][0]['price']==63
        invariant=dict(mirror_position=a['position'],shop_position=b['position'],start=m['before'],queued=m['after_copy_queued'],
                       mirror_inputs=[r.get('cmd') for r in a['rows']],shop_inputs=[r.get('cmd') for r in b['rows']],
                       copy_before=moment(a['rows'][2]),copy_after=moment(a['rows'][3]),
                       shop_before=moment(before),shop_after_streams=after['physical'])
        if ref is not None:
            for key in ref:assert invariant[key]==ref[key],(case,pick,key)
        ref=invariant
        comparisons.append(dict(repeat=run,original_copy=original.source.files.sha(source),
            original_control=original.source.files.sha(store),copy=m['card'],gameplay_draws_at_copy_gain=calls(m['before_effect_update'],m['acquired']),
            frames_to_gain=m['gain_frame'],draws=draws,draws_by_caller=dict(names),words_after=m['acquired'],
            stock_after=after['shop']['cards'][0]['id'],replacement_price=63,final_gold=116))
    assert comparisons[0]['words_after']!=comparisons[1]['words_after'] and comparisons[0]['stock_after']!=comparisons[1]['stock_after']
    return dict(original_position=case,selection=pick,original_seed=read(HERE/f'MIRROR_TRACE_{case}_{pick}_1.json.gz').get('seed'),
        controlled_stock_position=5904,observations=comparisons)

if __name__=='__main__':
    rows=[verify(i,j) for i,j in ((4398,1),(5748,0),(5748,2))]
    original.source.files.write(HERE/'MIRROR_PROCESS_AUDIT.json',dict(game=RETAIL,groups=rows))
    print('Verified three paired original repeats and six independent shop interventions',flush=True)
