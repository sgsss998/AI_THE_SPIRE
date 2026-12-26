"""Locate the first unsupported shop decision and preserve the physical goods, belt and cause."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from ..registered_inventory_controls import edition
from ..floor_ten_shop import source as store
from ..registered_family_candidate.campaign import files
from ..following_combat.capture import replay,step

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'registered_inventory_controls'
GAP='shop_potions_relics_cancel_and_full_native_mask_unverified'


def registered():
    audit=files.read(BASE/'AUDIT_367.json')
    root=BASE/'cohort'/audit['signature']/audit['runner']
    file=root/'RESULT_0_of_1.json'
    assert files.sha(file)==audit['report_sha256'] and audit['signature']==edition.interface_signature().state_sha256
    result=[]
    for entry in files.read(file)['rows']:
        if not entry['first'] or entry['first'][1]!='first_partial':continue
        path=root/'routes'/f'{entry["index"]:04}.json.gz'
        assert files.sha(path)==entry['record']
        with gzip.open(path,'rt') as hand:pack=json.load(hand)
        partial=pack['row']['first_partial']
        if partial['after']['gaps']!=[GAP]:continue
        n=partial['step'];assert entry['first'][0]==n
        result.append((entry['index'],pack['identity']['job'],pack['row']['actions'][:n],partial,entry['record']))
    assert len(result)==24
    return result


def one(args):
    idx,job,prefix,native,route=args
    engine,controller,before=replay(edition,job,prefix[:-1])
    after=step(controller,before,prefix[-1]);snapshot=store.observe(engine,after)
    assert list(after.action_gaps)==[GAP] and snapshot['mask']==native['after']['legal'] and after.page==native['after']['page']
    inner=engine._inner
    commands=getattr(inner,'_commands',{})
    hidden=[o for o in snapshot['offers'] if after.page=='SHOP_SCREEN' and o['enabled'] and not o['visible']]
    result=dict(index=idx,job=job,prefix=prefix,source_route=route,signature=edition.interface_signature().state_sha256,
        before_page=before.page,button=prefix[-1],after=snapshot,missing_physical_offers=hidden,
        registered_bindings={int(k):repr(v) for k,v in commands.items() if isinstance(k,int)})
    files.write(HERE/f'CASE_{idx:04}.json',result)
    return dict(index=idx,before=before.page,action=prefix[-1],page=after.page,gold=int(after.state.vector[2]),
        belt=snapshot['belt'],missing=[(o['name'],o['price']) for o in hidden],held=snapshot['held'])


if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(one,registered()))
    files.write(HERE/'SURVEY.json',dict(signature=edition.interface_signature().state_sha256,rows=rows))
    for row in rows:print(row['index'],row['page'],row['missing'],row['belt'])
