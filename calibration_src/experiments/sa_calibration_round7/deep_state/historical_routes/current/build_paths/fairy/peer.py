"""Record actual CommunicationMod snapshots and send one command per matching decision."""
import json
import os
from pathlib import Path
import selectors
import sys
import time

def run(root):
    root=Path(root);reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];started=False;asked=0;last=None;deadline=time.monotonic()+100
    def save(status):
        w=root/'state.tmp';w.write_text(json.dumps(dict(status=status,rows=rows,last=last)));w.replace(root/'state')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.2:print('state',flush=True);asked=time.monotonic()
        if not reader.select(.16):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,tail=buf.partition(b'\n');buf=bytearray(tail)
            try:msg=json.loads(line)
            except ValueError:continue
            if not msg.get('ready_for_command'):continue
            if not started:
                if 'start' in msg['available_commands']:
                    print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True);started=True
                continue
            if not msg.get('in_game'):continue
            g=msg['game_state'];combat=g.get('combat_state') or {};ms=combat.get('monsters',[])
            if g.get('floor') not in (50,51):continue
            last=dict(screen=g['screen_type'],hp=g['current_hp'],roster=[(m['id'],m['current_hp'],m['half_dead'],m['is_gone']) for m in ms],commands=msg['available_commands'],turn=combat.get('turn'));save('running')
            i=len(rows)
            fairy=g['potions'][0]
            if i==4 and len(ms)==3 and ms[2]['current_hp']==320 and ms[0]['is_gone'] and not ms[2]['half_dead']:
                if fairy['id']!='FairyPotion' or not fairy['can_discard'] or fairy['can_use'] or 'potion' not in msg['available_commands']:continue
                op='potion discard 0';rows.append(dict(command=op,snapshot=msg));save('running');print(op,flush=True);deadline=time.monotonic()+40;continue
            if i>=5:
                if fairy['id']!='Potion Slot':continue
                i-=1
            if i==5 and g['screen_type']=='COMPLETE' and 'proceed' in msg['available_commands']:
                rows.append(dict(command='proceed',snapshot=msg));save('running');print('proceed',flush=True);deadline=time.monotonic()+40;continue
            if i==6 and g['floor']==51 and g['screen_type']=='NONE' and len(ms)==2 and 'end' in msg['available_commands']:
                rows.append(dict(command=None,snapshot=msg));save('settled');return
            if len(ms)!=3 or g['screen_type']!='NONE' or 'end' not in msg['available_commands']:continue
            left,right,boss=ms
            if [m['id'] for m in ms]!=['Cultist','Cultist','AwakenedOne']:raise ValueError(last)
            ready=[all(m['current_hp']>0 for m in ms),right['is_gone'] and left['current_hp']>0 and boss['current_hp']==320,
                boss['half_dead'] and left['current_hp']>0,right['is_gone'] and left['is_gone'] and boss['half_dead'],
                left['is_gone'] and right['is_gone'] and boss['current_hp']==320 and not boss['half_dead']]
            if i>=5 or not ready[i]:continue
            op=('play 1 1','play 1 2','play 1 0','end','play 1 2')[i]
            if op!='end' and not combat['hand'][0]['is_playable']:continue
            rows.append(dict(command=op,snapshot=msg));save('running')
            print(op,flush=True);deadline=time.monotonic()+40
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
