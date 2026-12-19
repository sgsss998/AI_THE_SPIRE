"""Read settled original inputs, including drinking from the belt while choosing cards."""
import json
import os
import selectors
import sys
import time
from pathlib import Path

def main(root):
    config = json.loads((root / 'start').read_text())
    actions = config['choices']
    stream = selectors.DefaultSelector()
    stream.register(sys.stdin, selectors.EVENT_READ)
    pending = bytearray()
    rows = []
    previous = None
    started = False
    deadline = time.monotonic()+80
    queried = 0
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-queried>2:
            print('state',flush=True)
            queried=time.monotonic()
        if not stream.select(.2): continue
        pending.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in pending:
            line,_,pending = pending.partition(b'\n')
            try: packet = json.loads(line)
            except ValueError: continue
            if not packet.get('ready_for_command'): continue
            commands = packet.get('available_commands',[])
            if not packet.get('in_game'):
                if not started and 'start' in commands:
                    print('start THE_SILENT 20 '+config['display'],flush=True); started=True
                continue
            game = packet['game_state']
            if game['floor']!=config['stats'][3] or game['screen_type'] not in ('COMBAT_REWARD','CARD_REWARD'): continue
            row = dict(screen=game['screen_type'],floor=game['floor'],options=game.get('choice_list',[]), hp=game['current_hp'],
                max_hp=game['max_hp'],gold=game['gold'],deck=[[c['id'],c['upgrades']] for c in game['deck']],
                relics=[r['id'] for r in game['relics']],cards=[[c['id'],c['upgrades']] for c in game['screen_state'].get('cards',[])],
                belt=[p['id'] for p in game['potions']],rights=[[p['can_use'],p['can_discard']] for p in game['potions']])
            if row==previous: continue
            previous=row
            if len(rows)==len(actions):
                (root/'result.tmp').write_text(json.dumps(dict(status='settled',rows=[*rows,row])))
                (root/'result.tmp').replace(root/'result')
                return
            label=actions[len(rows)]
            if label.startswith('potion'):
                if 'potion' not in commands: continue
                cmd=label
            else:
                if label=='first-card': label=row['options'][0]
                if label not in row['options'] or 'choose' not in commands: continue
                cmd='choose '+str(row['options'].index(label))
            rows.append(dict(row,sent=cmd,selected=label))
            print(cmd,flush=True)
            deadline=time.monotonic()+30
if __name__=='__main__':
    main(Path(sys.argv[1]))
