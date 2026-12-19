"""Finish the three distinct selections on the original Astrolabe screen."""

def next_card(game, legal, suggested, repeated):
    view = game['screen_state']
    if (game['screen_type'] != 'GRID' or game.get('room_type') != 'TreasureRoomBoss'
            or view.get('num_cards') != 3 or any(view.get(k) for k in ('any_number', 'for_purge', 'for_upgrade'))
            or not any(r['id'] == 'Astrolabe' for r in game.get('relics', []))):
        return None
    rows = view['cards']
    selected = {card['uuid'] for card in view['selected_cards']}
    uuids = [row['uuid'] for row in rows]
    if len(set(uuids)) != len(rows) or not selected.issubset(uuids):
        raise ValueError('Astrolabe queued an ambiguous physical card')
    if len(selected) == 3:
        return 172 if 172 in legal else None
    if suggested in range(110,110 + len(rows)) and not repeated and uuids[suggested-110] not in selected:
        return None
    return next((110+i for i,uid in enumerate(uuids)
                 if uid not in selected and 110+i in legal and (not repeated or suggested != 110+i)),None)
