"""Independently compare each purchased object, comparable menu, replacement and random stream."""
from collections import Counter
import gzip
import json
from ...background_native.offscreen_probe import RETAIL
from . import prediction as rule
from .source import files

HERE = rule.HERE


def commands(row):
    shop = row['shop']
    choices = ['purge'] if shop['purge_available'] and shop['purge_cost'] <= row['gold'] else []
    for family in ('cards','relics','potions'):
        choices.extend(item['name'].lower() for item in shop[family] if item['price'] <= row['gold'])
    assert choices == row['choices']


def compare(path):
    with gzip.open(path, 'rt') as handle:
        game = json.load(handle)
    before, after = game['rows'][1:3]
    slot = game['slot']
    assert game['source'] == RETAIL and game['status'] == 'settled' and slot in (5,6)
    assert before['page'] == after['page'] == 'SHOP_SCREEN'
    assert game['position'] == files.sha(HERE/f'POSITION_{path.name.split("_")[1]}.json')
    commands(before)
    commands(after)
    old, new = before['shop']['cards'][slot], after['shop']['cards'][slot]
    assert before['choices'][int(before['cmd'].split()[1])] == old['name'].lower()
    for key in ('hp','max_hp','relics','belt'):
        assert before[key] == after[key], key
    held = dict(before['relics'])
    assert 'The Courier' in held
    start, end = before['physical'], after['physical']
    expected = rule.replacement(start['card'],start['merchant'],'Membership Card' in held)
    assert (new['id'],new['rarity'],new['price']) == (expected['name'],expected['rarity'],expected['price'])
    assert new['upgrades'] == 0 and new['uuid'] != old['uuid']
    assert after['deck'] == before['deck'] + [[old['id'],old['upgrades'],old['uuid']]]
    assert before['shop'].keys() == after['shop'].keys()
    assert all(before['shop'][k] == after['shop'][k] for k in before['shop'] if k != 'cards')
    old_goods, new_goods = before['shop']['cards'], after['shop']['cards']
    assert old_goods[:slot]+old_goods[slot+1:] == new_goods[:slot]+new_goods[slot+1:]
    assert after['gold'] == end['gold'] == before['gold']-old['price']+(9 if 'CeramicFish' in held else 0)
    assert all(end[k] == start[k] for k in start if k not in ('gold','card','merchant'))
    for k in ('card','merchant'):
        assert tuple(map(int,end[k])) == expected[k], k
    result = dict(case=path.name,sha256=files.sha(path),slot=slot,bought=old['id'],paid=old['price'],
                  replacement=new['id'],price=new['price'],next_gold=after['gold'],held=sorted(held))
    if 'sale' in game:
        sale = game['sale']
        assert sale['pool'] == rule.POOL and sale['rare_chance'] == .3
        assert (sale['id'],sale['paid'],sale['gold']) == (old['id'],old['price'],before['gold']-old['price'])
        audible = sale['sound_registered'] and not sale['muted_background']
        a,b,calls = rule.presentation(sale['before'],audible)
        assert (a,b) == tuple(map(int,sale['after']))
        result.update(process_draws=calls,audible=audible)
    return result


def run():
    reports = [compare(path) for spec in ('RETAIL_*','PROCESS_*','SILENT_*') for path in sorted(HERE.glob(spec))]
    counts = Counter(r.get('process_draws') for r in reports)
    assert counts == {None:17,6:6,5:2}
    assert len({r['case'].split('_')[1] for r in reports}) == 11
    assert rule.POOL == sorted(rule.POOL,key=lambda row:row[0].encode('utf-16-be'))
    out=dict(source=RETAIL,pool=files.sha(HERE/'POOL.json'),purchases=17,locations=11,
             extra_audible=6,extra_inaudible=2,rows=reports)
    files.write(HERE/'SALES_AUDIT.json',out)
    print('Verified 17 purchases and 8 original process controls',flush=True)


if __name__=='__main__':
    run()
