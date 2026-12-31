"""Run only the requested ordinary controls, one per acknowledged original state."""
import json
import os
import selectors
import sys
import time
from pathlib import Path

def run(root):
    plan=json.loads((root/'native-plan').read_text())
    rows=[];last=None;started=False;last_poll=0;buf=bytearray()
    stream=selectors.DefaultSelector()
    stream.register(sys.stdin,selectors.EVENT_READ)
    def finish(reason):
        tmp=root/'result.tmp'
        tmp.write_text(json.dumps(dict(status='settled',reason=reason,rows=rows)))
        tmp.replace(root/'result')
    print('ready',flush=True)
    until=time.monotonic()+85
    while time.monotonic()<until:
        if time.monotonic()-last_poll>.8:
            print('state',flush=True);last_poll=time.monotonic()
        if not stream.select(.15):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:msg=json.loads(line)
            except ValueError:continue
            if msg.get('error'):return finish({'original_error':msg['error']})
            if not msg.get('ready_for_command'):continue
            available=msg.get('available_commands',[])
            if not msg.get('in_game'):
                if not started and 'start' in available:
                    started=True;print('start THE_SILENT 20 '+plan['display'],flush=True)
                continue
            g=msg['game_state'];c=g.get('combat_state') or {}
            if g['floor']!=50 or not c or not (root/'uuid-map').exists():continue
            ids=json.loads((root/'uuid-map').read_text())
            if not rows and (len(c['hand'])!=7 or any(x['uuid'] not in ids for x in c['hand']) or c['player']['energy']!=2):continue
            stable=[g['screen_type'],g.get('screen_state'),g['current_hp'],g['potions'],c]
            if stable==last:continue
            if rows and rows[-1]['command']=='@wait corpse' and c['monsters'][1]['powers']:continue
            index=len(rows);cmd=plan['commands'][index] if index<len(plan['commands']) else None
            if g['screen_type']=='NONE' and 'end' not in available:continue
            rows.append(dict(index=index,command=cmd,snapshot=msg,uuids=ids))
            if cmd is None:return finish('complete')
            if cmd=='@wait corpse':
                last=stable;continue
            if cmd.split()[0] not in available:return finish({'unavailable':cmd,'available':available})
            last=stable;until=time.monotonic()+25;print(cmd,flush=True)
    finish({'timeout':len(rows)})
if __name__=='__main__':run(Path(sys.argv[1]))
