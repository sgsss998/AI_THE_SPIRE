"""Bind duplicate merchant potions by their affordable command and their physical shelf positions."""
from .. import session as shop
from ...shop_range.followup.effects import POOL
from ...shop.verify import view

POTION_IDS = {p['id']: p['wire'] for p in POOL}

def bind(row, frame, engine):
    g = row['before']['raw']['game_state']
    j = row['aid'] - 110
    choices = g.get('choice_list') or []
    if g['screen_type'] != 'SHOP_SCREEN' or frame.page != 'SHOP_SCREEN' or not 0 <= j < len(choices):
        return None
    items = g['screen_state']
    bottles = items.get('potions', [])
    name = view.norm(choices[j])
    if sum(view.norm(p['name']) == name for p in bottles) < 2:
        return None
    def absent(reason):
        return None, dict(reason=reason, native_choice=choices[j])
    gold = g['gold']
    available = []
    if items['purge_available'] and items['purge_cost'] <= gold:
        available.append(('purge', None, 'purge'))
    for kind in ('cards','relics','potions'):
        available.extend((kind, i, view.norm(item['name'])) for i,item in enumerate(items[kind]) if item['price'] <= gold)
    if [a[2] for a in available] != [view.norm(label) for label in choices] or available[j][0] != 'potions':
        return absent('Original choice index differs from its independently reconstructed affordable shelf')
    # The recorder does not expose StorePotion.slot on a partly sold rack.
    # All three initial slots are present here; incomplete racks require sale history.
    if len(bottles) != 3:
        return absent('Original rack is partially sold and the original slot history is unavailable')
    inner = engine._source
    raw = inner._current
    if raw.engine_steps != frame.engine_steps or raw.packet_sha256 != raw.choice_metadata['packet_sha256']:
        return absent('Stale physical shelf')
    try:
        rows = shop.shop_rows(raw.raw_base)
    except ValueError:
        return absent('Invalid merchant shelf')
    seen = [(pos, slot, v) for pos,(slot,v) in enumerate(rows) if v[0] == 3]
    by_slot = {slot:(pos,v) for pos,slot,v in seen}
    if set(by_slot) != {10,11,12} or raw.raw_base[2] != gold:
        return absent('Different merchant gold or physical potion inventory')
    public = {p:v for p,v in view.options(frame) if v[0] == 3}
    expected = {}
    for i,item in enumerate(bottles):
        pos, v = by_slot[10+i]
        if item['id'] not in POTION_IDS or int(v[1]) != POTION_IDS[item['id']] or v[3] != item['price'] or int(v[5]) != int(item['price'] <= gold):
            return absent('Original physical potion type, price or affordability differs')
        expected[pos] = v
    if expected != public:
        return absent('Public model shelf differs from its physical item rows')
    ordinal = available[j][1]
    slot = 10 + ordinal
    pos, v = by_slot[slot]
    obj = raw.choice_metadata['choices'][slot]
    refs = [b for b in raw.bindings if b.operation == 'shop_internal_slot' and b.choice_row == slot]
    if (obj['slot'] != slot or obj['kind_name'] != 'POTION' or obj['parameters'] != v[1:5] or not obj['described']
        or obj['source_ref']['container'] != 'displayed_shop_slots' or obj['sim_action'] != 81+slot
        or v[5] and (not obj['legal'] or not raw.backend_mask[81+slot] or len(refs) != 1 or refs[0].simulator_id != 81+slot)):
        return absent('Physical original choice lacks a corresponding simulator item slot')
    item = bottles[ordinal]
    return 110+pos, dict(binding='ordered affordable original StorePotion and physically bound simulator shelf',
        original_store_slot=ordinal, original_index=j, retail_id=item['id'], price=item['price'],
        price_before=gold, simulator_store_slot=slot, simulator_command=81+slot, public_row=pos)
