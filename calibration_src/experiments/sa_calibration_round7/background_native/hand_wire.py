"""Bind independently observed card choices and preview controls to the game's private keys."""
from __future__ import annotations
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class CheckedKey:
    command:str
    expected_uuid:str|None
    session:str
    sequence:int
    decision_hash:str


def encode(snapshot,aid,observed):
    raw=snapshot['raw'];game=raw['game_state'];view=game['screen_state']
    if (not raw.get('ready_for_command') or not raw.get('in_game') or game.get('screen_type')!='HAND_SELECT'
            or 'key' not in raw['available_commands'] or type(aid) is not int
            or not snapshot.get('session') or not snapshot.get('decision_hash') or type(snapshot.get('sequence')) is not int):
        raise ValueError('Expected an observed, ready, private hand-selection decision')
    ids=[str(UUID(c['uuid'])) for c in view['hand']+view['selected']]
    if len(ids)!=len(set(ids)):raise ValueError('Ambiguous card instances')
    if 110<=aid<120 and aid-110<len(view['hand']):
        j=aid-110;card=view['hand'][j]
        if ('choose' not in raw['available_commands'] or observed!={'type':'choose','choice_index':j,
                'object_id':card['id'],'object_uuid':card['uuid']}):
            raise ValueError('Selected physical hand row does not match its independent evidence')
        cmd='key CARD_'+str(j+1);uid=card['uuid']
    elif aid==172 and 'confirm' in raw['available_commands'] and observed=={'type':'confirm'} and (view['selected'] or view['can_pick_zero']):
        cmd='key CONFIRM';uid=None
    else:raise ValueError('No confirmed row or button')
    return CheckedKey(cmd,uid,snapshot['session'],snapshot['sequence'],snapshot['decision_hash'])


def verified(before,command,after):
    if ((before['session'],before['sequence'],before['decision_hash'])!=(command.session,command.sequence,command.decision_hash)
            or after['session']!=command.session or after['sequence']<=before['sequence']):return False
    a=before['raw']['game_state'];b=after['raw']['game_state']
    if (a['seed'],a['floor'])!=(b['seed'],b['floor']):return False
    if command.expected_uuid:
        if b.get('screen_type')!='HAND_SELECT':return False
        old=[v['uuid'] for v in a['screen_state']['selected']]
        return [v['uuid'] for v in b['screen_state']['selected']]==old+[command.expected_uuid]
    chosen={c['uuid'] for c in a['screen_state']['selected']}
    # R6 evidence is a discard; future effects need their own destination receipt.
    disc={c['uuid'] for c in b.get('combat_state',{}).get('discard_pile',[])}
    return b.get('screen_type')!='HAND_SELECT' and chosen <= disc

def hand_receipt(before,command,after):
    """Check the selected native instances and distinguish their actual destinations."""
    if command.expected_uuid:
        return dict(selected=command.expected_uuid) if verified(before,command,after) else None
    if ((before['session'],before['sequence'],before['decision_hash'])!=(command.session,command.sequence,command.decision_hash)
            or before['session']!=after['session'] or before['sequence']>=after['sequence']):
        return None
    a=before['raw']['game_state'];b=after['raw']['game_state']
    if (a['seed'],a['floor'])!=(b['seed'],b['floor']) or b.get('screen_type')=='HAND_SELECT':return None
    chosen=[c['uuid'] for c in a['screen_state']['selected']]
    if not chosen and not a['screen_state']['can_pick_zero']:return None
    piles=b.get('combat_state') or {}
    destinations={uid:[k for k in ('hand','draw_pile','discard_pile','exhaust_pile','limbo')
                       if any(c['uuid']==uid for c in piles.get(k,[]))] for uid in chosen}
    return dict(confirmed=chosen,observed_destinations=destinations)


def event_purge_preview(raw):
    game = raw.get('game_state', {})
    grid = game.get('screen_state', {})
    commands = set(raw.get('available_commands', ()))
    return (raw.get('ready_for_command') and raw.get('in_game') and game.get('room_type') == 'EventRoom'
            and game.get('screen_type') == 'GRID' and grid.get('for_purge') is True
            and grid.get('num_cards') == 1 and grid.get('confirm_up') is True
            and not grid.get('for_upgrade') and not grid.get('for_transform')
            and {'confirm', 'cancel', 'key'} <= commands)


def neow_upgrade_preview(raw):
    game = raw.get('game_state', {})
    grid = game.get('screen_state', {})
    commands = set(raw.get('available_commands', ()))
    return (raw.get('ready_for_command') and raw.get('in_game') and game.get('room_type') == 'NeowRoom'
            and game.get('floor') == 0 and game.get('screen_type') == 'GRID'
            and grid.get('num_cards') == 1 and grid.get('confirm_up') is True
            and grid.get('for_upgrade') is True and not grid.get('for_purge') and not grid.get('for_transform')
            and {'confirm', 'cancel', 'key'} <= commands)


def _grid_cancel_receipt(before, after, preview, required_flag):
    prior, current = before['raw'], after['raw']
    if (before['session'] != after['session'] or after['sequence'] <= before['sequence']
            or not preview(prior) or not current.get('in_game') or not current.get('ready_for_command')):
        return None
    a, b = prior['game_state'], current['game_state']
    first, second = a['screen_state'], b.get('screen_state', {})
    if (any(a.get(k) != b.get(k) for k in ('seed','act','floor','room_type','screen_type','gold','current_hp','max_hp'))
            or second.get('confirm_up') is not False or second.get(required_flag) is not True
            or second.get('num_cards') != 1 or second.get('selected_cards') != []
            or 'choose' not in current.get('available_commands', ())):
        return None
    def identity(cards):
        return [(str(UUID(c['uuid'])), c['id'], c['upgrades']) for c in cards]
    try:
        shown = identity(first['cards'])
        deck = identity(a['deck'])
        if not shown or len({c[0] for c in deck}) != len(deck) or len(set(shown)) != len(shown):
            return None
        if not set(shown) <= set(deck) or shown != identity(second['cards']) or deck != identity(b['deck']):
            return None
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    return {'restored_rows': [c[0] for c in shown], 'unchanged_deck': [c[0] for c in deck]}


def purge_cancel_receipt(before, after):
    return _grid_cancel_receipt(before, after, event_purge_preview, 'for_purge')


def upgrade_cancel_receipt(before, after):
    return _grid_cancel_receipt(before, after, neow_upgrade_preview, 'for_upgrade')


def use_grid_cancel_key(aid, raw):
    return aid == 173 and (event_purge_preview(raw) or neow_upgrade_preview(raw))


def grid_cancel_evidence(before, after):
    if neow_upgrade_preview(before['raw']):
        return 'private_upgrade_cancel', upgrade_cancel_receipt(before, after)
    return 'private_purge_cancel', purge_cancel_receipt(before, after)
