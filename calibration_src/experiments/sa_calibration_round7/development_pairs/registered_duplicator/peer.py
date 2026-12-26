"""Follow the actual shrine to the map. Record any card preview or extra confirmation explicitly."""
import json
import os
from pathlib import Path
import selectors
import sys
import time

def run(root):
    cfg=json.loads((root/'plan').read_bytes())
    stream=selectors.DefaultSelector()
    stream.register(sys.stdin,selectors.EVENT_READ)
    rows=[];buf=b'';boot=False;deadline=time.monotonic()+125;query=0
    def save(status):
        t=root/'result.tmp';t.write_text(json.dumps(dict(status=status,rows=rows)));t.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>=query:
            print('state',flush=True);query=time.monotonic()+.6
        if not stream.select(.1):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:packet=json.loads(line)
            except ValueError:continue
            if packet.get('error'):return save('command_rejected')
            if not packet.get('ready_for_command'):continue
            commands=packet['available_commands']
            if not packet.get('in_game'):
                if not boot and 'start' in commands:
                    boot=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            g=packet['game_state'];ss=g['screen_state'];ui=g['screen_type']
            if g['floor']!=cfg['stats'][3] or ui not in ('MAP','EVENT','GRID'):continue
            if ui=='EVENT' and ss['event_id']!='Duplicator':continue
            if not rows and ui!='EVENT':continue
            def cards(values):return [[c['id'],c['upgrades'],c['uuid']] for c in values]
            deck=cards(g['deck']);shown=cards(ss.get('cards',[]))
            state=dict(screen=ui,options=g.get('choice_list',[]),commands=commands,
                       cards=shown,selected=cards(ss.get('selected_cards',[])),confirm=ss.get('confirm_up'),
                       deck=deck,stats=[g[k] for k in ('current_hp','max_hp','gold','floor','act')],
                       held=[[r['id'],r['counter']] for r in g['relics']],
                       belt=[[x['id'],x['can_use'],x['can_discard']] for x in g['potions']])
            if rows and rows[-1]['state']==state:continue
            if not rows:
                if 'choose' not in commands or len(state['options'])!=2:continue
                command='choose '+('1' if cfg['position'] is None else '0')
            elif ui=='GRID':
                if not any(x['state']['screen']=='GRID' for x in rows):
                    if cfg['position'] is None or 'choose' not in commands:continue
                    uuid=rows[0]['state']['deck'][cfg['position']][2]
                    ids=[i for i,c in enumerate(shown) if c[2]==uuid]
                    if len(ids)!=1:return save('lost_original_deck_identity')
                    command='choose '+str(ids[0])
                elif state['confirm'] and 'confirm' in commands:command='confirm'
                else:continue
            elif ui=='EVENT':
                if len(state['options'])!=1 or 'choose' not in commands:continue
                if cfg['position'] is not None and len(deck)!=len(rows[0]['state']['deck'])+1:continue
                command='choose 0'
            else:
                if ui!='MAP':continue
                rows.append(dict(state=state,command=None));return save('settled')
            rows.append(dict(state=state,command=command));save('running')
            print(command,flush=True);deadline=time.monotonic()+42
    save('timeout')

if __name__=='__main__':run(Path(sys.argv[1]))
