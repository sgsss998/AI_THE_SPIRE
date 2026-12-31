"""Compare randomized controls using every physical Mirror and Courier input."""
from collections import Counter
from .original import HERE, CASES, mirror_trace, original, positions
from ..registered_shop_acquisitions import mirror_audit as checks
from ..registered_shop_frontiers import sales_audit
from ..registered_courier_relic_stock.rules import calls

def verify(index, pick):
    prior = {}
    results = {}
    for reduced in (False, True):
        repeats = []
        for repeat in (1, 2):
            suffix=f'{index}_{pick}_{int(reduced)}_{repeat}.json.gz'
            card_path,shop_path=HERE/('TRACE_'+suffix),HERE/('STOCK_'+suffix)
            card,shop = map(checks.read,(card_path,shop_path))
            assert card['source']==shop['source']==checks.RETAIL and card['status']==shop['status']=='settled'
            m=card['mirror']
            assert m['disabled_effects'] is reduced and m['fast_mode'] is True
            assert m['before']==list(map(str,mirror_trace.WORDS)) and m['queued_frame']==0 and m['gain_frame']==30
            assert card['position']==original.source.files.sha(positions.HERE/f'POSITION_{index}.json')
            before,after=card['rows'][2:4]
            chosen=before['shop']['cards'][pick]
            assert m['uid']==chosen['uuid'] and m['card']==chosen['id']
            assert before['deck']==after['deck'][:-1] and after['deck'][-1][:2]==[chosen['id'],chosen['upgrades']]
            assert after['deck'][-1][2] not in {x[2] for x in before['deck']}
            delta=6 if chosen['id']=='AscendersBane' and 'Darkstone Periapt' in dict(before['relics']) else 0
            assert (after['hp'],after['max_hp'])==(before['hp']+delta,before['max_hp']+delta)
            observed = Counter(next(x for x in t[1:] if not x.startswith(('MathUtils','RandomXS128')))
                               for t in m['stack_trace'])
            span=calls(m['before'],m['acquired'])
            assert span==len(m['stack_trace']) and observed['Soul.setSharedVariables']==4 and observed['CardPoofParticle.<init>']==600
            if reduced:
                expected={'Soul.setSharedVariables':4,'CardPoofParticle.<init>':600}
                if delta:expected.update({'HealVerticalLineEffect.<init>':90,'HealEffect.<init>':37,'HealNumberEffect.<init>':3})
                assert dict(observed)==expected
            sale=shop['sale'];old,new=shop['rows'][1:3]
            sales_audit.commands(old);sales_audit.commands(new)
            assert sale['before']==m['acquired'] and original.source.files.sha(checks.HERE.parent/'registered_shop_frontiers'/'POSITION_5904.json')==shop['position']
            assert sale['id']==old['shop']['cards'][0]['id']=='Skewer'
            assert old['gold']==178 and sale['paid']==71 and new['gold']==116
            assert new['deck']==old['deck']+[['Skewer',0,old['shop']['cards'][0]['uuid']]]
            assert new['shop']['cards'][0]['price']==63
            invariant=dict(position=card['position'],copy_before=checks.moment(before),copy_after=checks.moment(after),
                    initial=m['before'],queued=m['after_copy_queued'],store_before=checks.moment(old),
                    store_streams_after=new['physical'],store_commands=[r.get('cmd') for r in shop['rows']],
                    copy_commands=[r.get('cmd') for r in card['rows']])
            if prior:assert prior==invariant
            prior=invariant
            repeats.append(dict(repeat=repeat,reduced_effects=reduced,frames=m['gain_frame'],copy=m['card'],copy_calls=span,
                 copied_hp_delta=delta,call_sites=dict(observed),copy_end=m['acquired'],replacement=new['shop']['cards'][0]['id'],
                 copy_trace=original.source.files.sha(card_path),shop_trace=original.source.files.sha(shop_path)))
        same_words=repeats[0]['copy_end']==repeats[1]['copy_end']
        same_item=repeats[0]['replacement']==repeats[1]['replacement']
        assert same_words==reduced and (not same_words or same_item)
        results['reduced' if reduced else 'normal']=dict(same_words=same_words,same_item=same_item,repeats=repeats)
    return results

if __name__=='__main__':
    groups={k:verify(k,v) for k,v in CASES.items()}
    original.source.files.write(HERE/'VISUAL_CONTROL.json',dict(game=checks.RETAIL,
               copies=16,independent_courier_purchases=16,frames_each=30,
               registered_words=mirror_trace.WORDS,groups=groups))
    print([(i,x['normal']['same_item'],x['reduced']['same_item']) for i,x in groups.items()],flush=True)
