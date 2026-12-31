"""Use original game commands and capture a settled before/after for each drink or discard."""
import json
import os
import selectors
import sys
import time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'start').read_bytes())
    rows=[]; pending=bytearray(); started=False
    def save(status,diagnostic):
        out=root/'result.tmp'
        out.write_text(json.dumps(dict(status=status,rows=rows,last=diagnostic)))
        out.replace(root/'result')
    watch=selectors.DefaultSelector()
    watch.register(sys.stdin,selectors.EVENT_READ)
    end=time.monotonic()+90;asked=0;last={}
    print('ready',flush=True)
    while time.monotonic()<end:
        if time.monotonic()-asked>1:
            print('state',flush=True);asked=time.monotonic()
        if not watch.select(.2):continue
        pending.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in pending:
            line,_,pending=pending.partition(b'\n')
            try:msg=json.loads(line)
            except ValueError:continue
            if msg.get('error'):return save('error',msg['error'])
            if not msg.get('ready_for_command'):continue
            commands=msg.get('available_commands',[])
            if not msg.get('in_game'):
                if not started and 'start' in commands:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            g=msg['game_state']
            if g['floor']!=cfg['stats'][3] or g['screen_type'] not in ('COMBAT_REWARD','CARD_REWARD'):continue
            mark=root/'potion-state'
            if not mark.exists() or not (root/'keys').exists():continue
            view=g['screen_state'];rng=json.loads(mark.read_bytes())
            belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']]
            if [p[0] for p in belt]!=rng['belt'] or g['current_hp']!=rng['hp']:continue
            row=dict(hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],floor=g['floor'],page=g['screen_type'],
                     belt=belt,words=[int(x) for x in rng['words']],commands=commands,rewards=view.get('rewards',[]),
                     options=g.get('choice_list',[]),cards=[[c['id'],c['upgrades']] for c in view.get('cards',[])],
                     keys=json.loads((root/'keys').read_bytes()),deck=[[c['id'],c['upgrades']] for c in g['deck']],
                     relics=[[r['id'],r['counter']] for r in g['relics']],bowl=view.get('bowl_available'),skip=view.get('skip_available'))
            if rows and all(row[k]==rows[-1][k] for k in row):continue
            last=row;rows.append(row)
            if len(rows)>len(cfg['commands']):return save('settled',row)
            act=cfg['commands'][len(rows)-1]
            if act=='card':act='choose '+str(row['options'].index('card'))
            if act.split()[0] not in commands:return save('error',act)
            row['sent']=act;save('running',row)
            print(act,flush=True)
    save('incomplete',last)
if __name__=='__main__':run(Path(sys.argv[1]))
