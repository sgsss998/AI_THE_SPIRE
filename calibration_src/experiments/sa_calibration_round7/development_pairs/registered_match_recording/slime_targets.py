"""Translate live slime targets to original monster-array positions after the second split."""


def slime_positions(raw):
    game = raw['game_state']
    combat = game.get('combat_state') or {}
    monsters = combat.get('monsters', [])
    if len(monsters) <= 6 or game['room_type'] != 'MonsterRoomBoss':
        return None
    allowed = {'SlimeBoss', 'SpikeSlime_L', 'AcidSlime_L', 'SpikeSlime_M', 'AcidSlime_M'}
    if len(monsters) != 7 or {m['id'] for m in monsters} != allowed:
        return None
    if any(m['half_dead'] or (m['current_hp'] <= 0) != m['is_gone'] for m in monsters):
        return None
    positions = [i for i,m in enumerate(monsters) if not m['is_gone']]
    if not 1 <= len(positions) <= 4:
        return None
    return positions


def slime_command(action, positions):
    command = action.to_command()
    target = getattr(action, 'target_index', None)
    if not target:
        return command
    words = command.split()
    if (words[0] not in ('play','potion') or int(words[-1]) != target-1
            or not 1 <= target <= len(positions)):
        raise ValueError('Ambiguous target in the original slime group')
    words[-1] = str(positions[target-1])
    return ' '.join(words)


def transform(peer):
    from pathlib import Path
    shared = Path(__file__).read_text().split('\ndef transform(peer):')[0]
    marker = 'def main(root):'
    assert peer.count(marker) == 1
    additions = '''
def choose_with_slimes(snapshot, previous, tools):
    raw = snapshot['raw']
    positions = slime_positions(raw)
    if positions is None:
        return select_action(snapshot, previous, tools)
    game = raw['game_state']
    combat = game['combat_state']
    projected = dict(combat, monsters=[combat['monsters'][j] for j in positions])
    view = dict(snapshot, raw=dict(raw, game_state=dict(game, combat_state=projected)))
    aid, cmd, key, action, legal, reason = select_action(view, previous, tools)
    wire = slime_command(action, positions) if getattr(action, 'target_index', None) else cmd
    return aid, wire, key, action, legal, reason
'''
    marker2 = 'record(out/\'ACTIONS.jsonl\',previous);pending=None'
    assert peer.count(marker2) == 1
    peer = peer.replace(marker2, """positions=slime_positions(before['raw'])
                    if positions is not None:
                        previous['slime_target_positions']=positions
                        if getattr(action, 'target_index', None) and slime_command(action, positions)!=cmd:
                            raise ValueError('Unverified original slime target')
                    """ + marker2)
    old = 'reason=select_action(snapshot,previous,tools)'
    assert peer.count(old) == 1
    return peer.replace(old, 'reason=choose_with_slimes(snapshot,previous,tools)').replace(marker, shared+additions+'\n'+marker)
