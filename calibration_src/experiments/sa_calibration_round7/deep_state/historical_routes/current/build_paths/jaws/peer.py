"""Collect the original result of dying to thorns during a Jaw Worm's Thrash."""
import json
import os
import selectors
import sys
import time
from pathlib import Path

def run(folder):
    root=Path(folder)
    reader=selectors.DefaultSelector()
    reader.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray()
    rows=[]
    deadline=time.monotonic()+110
    asked=0
    started=False
    last=None
    def save(status):
        tmp=root/'state.tmp'
        tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last)))
        tmp.replace(root/'state')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.2:
            print('state',flush=True)
            asked=time.monotonic()
        if not reader.select(.16):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,tail=buf.partition(b'\n')
            buf=bytearray(tail)
            try:s=json.loads(line)
            except ValueError:continue
            if not s.get('ready_for_command'):continue
            commands=s['available_commands']
            if not started:
                if 'start' in commands:
                    print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True)
                    started=True
                continue
            if not s.get('in_game'):continue
            g=s['game_state']
            c=g.get('combat_state',{})
            actors=c.get('monsters',[])
            last=dict(floor=g['floor'],screen=g['screen_type'],actors=[(m['id'],m['current_hp'],m['block'],m['intent']) for m in actors],commands=commands)
            save('running')
            if g['floor']!=44 or len(actors)!=3 or 'end' not in commands:continue
            target=actors[0]
            if not rows:
                if (target['current_hp'],target['block'],target['intent'])!=(2,0,'ATTACK_DEFEND'):continue
                cmd='end'
            elif len(rows)==1:
                if target['current_hp']!=0 or c['turn']!=2:continue
                if not g['potions'][0]['can_discard']:continue
                cmd='potion discard 0'
            else:
                if g['potions'][0]['id']!='Potion Slot':continue
                rows.append(dict(snapshot=s,command=None));save('settled');return
            rows.append(dict(snapshot=s,command=cmd));save('running')
            print(cmd,flush=True)
            deadline=time.monotonic()+40
    save('unmatched')

if __name__=='__main__':run(sys.argv[1])
