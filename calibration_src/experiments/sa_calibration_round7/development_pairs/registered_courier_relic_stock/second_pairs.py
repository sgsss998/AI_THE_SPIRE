"""Compare both actual successive shop payments, stock, card object and random streams."""
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_random12_boundaries.session import LEAVE
from ..registered_shop_frontiers import sales_audit,source
from . import candidate,followup,original,pairs,second_sale

def one(case):
    i,relic,card=case
    path=original.HERE/f'SECOND_{i}_{relic}_{card}.json.gz';game=pairs.get(path)
    opened,before,after=game['rows'][1:4]
    assert (opened['page'],before['page'],after['page'])==('SHOP_SCREEN',)*3
    with TemporaryDirectory() as root:
        selected=Path(root)/f'RETAIL_{i}_slot{card}.json.gz'
        value=dict(game,rows=[game['rows'][0],before,after])
        selected.write_bytes(gzip.compress(json.dumps(value).encode(),mtime=0))
        actual=sales_audit.compare(selected)
    parent=candidate.wrap(pairs.parent)
    ed=followup.wrap(parent)
    case=source.files.read(source.HERE/f'CASE_{i}.json')
    e,ss,f=source.replay(ed,case['job'],[])
    for aid in case['prefix']:
        if f.page==LEAVE:f=source.step(ss,f,110)
        f=source.step(ss,f,aid)
    pairs.assets(e,f,opened)
    first=next(x for x in case['after']['offers'] if x['slot']==relic)['public']
    f=source.step(ss,f,first)
    pairs.assets(e,f,before)
    assert f.policy_mask==f.supported_actions and not f.action_gaps
    q=next(x for x in source.store.observe(e,f)['offers'] if x['slot']==card)
    second=q['public'];assert q['enabled'] and q['visible']
    assert before['choices'][second-110]==before['shop']['cards'][card]['name'].lower()
    f=source.step(ss,f,second)
    pairs.assets(e,f,after)
    sale=e._courier_reward_process.record['colorless_purchases'][-1]
    for k,v in [('replacement','replacement'),('next_price','price'),('paid','paid'),('after_gold','next_gold')]:
        assert sale[k]==actual[v]
    return dict(index=i,relic_slot=relic,card_slot=card,first=first,second=second,signature=ed.interface_signature().state_sha256,
                source=source.files.sha(path),bought=actual['bought'],paid=sale['paid'],replacement=sale['replacement'],
                next_price=sale['next_price'],gold=sale['after_gold'],final_gaps=list(f.action_gaps))

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(one,second_sale.CASES))
    source.files.write(original.HERE/'SECOND_PUBLIC_PAIRS.json',dict(rows=rows))
    print('Verified five consecutive colorless purchases',flush=True)
