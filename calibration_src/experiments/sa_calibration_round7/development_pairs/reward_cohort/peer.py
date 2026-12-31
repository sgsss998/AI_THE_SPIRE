"""Choose the real reward row by type and record the settled wallet, belt, keys and relic counters."""
from pathlib import Path
import json, os, selectors, sys, time

def run(root):
    cfg=json.loads((root/'start').read_text())
    command=cfg['action']
    states=[]
    events=[]
    last=None
    def save(status,last):
        temp=root/'result.tmp'
        temp.write_text(json.dumps(dict(status=status,rows=states,events=events,last=last)))
        temp.replace(root/'result')
    rd=selectors.DefaultSelector()
    rd.register(sys.stdin,selectors.EVENT_READ)
    pending=bytearray()
    started=False
    queried=0
    print('ready',flush=True)
    deadline=time.monotonic()+85
    while time.monotonic()<deadline:
        if time.monotonic()-queried>1:
            print('state',flush=True)
            queried=time.monotonic()
        if not rd.select(.15):continue
        pending.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in pending:
            line,_,pending=pending.partition(b'\n')
            try:packet=json.loads(line)
            except ValueError:continue
            if not packet.get('ready_for_command'):continue
            commands=packet.get('available_commands',[])
            if not packet.get('in_game'):
                if not started and 'start' in commands:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True)
                    started=True
                continue
            g=packet['game_state']
            if g['floor']!=cfg['stats'][3] or not (root/'keys').exists():continue
            screen=g.get('screen_state',{})
            rows=screen.get('rewards',[])
            state=dict(hp=[g['current_hp'],g['max_hp']],gold=g['gold'],floor=g['floor'],
                       screen=g['screen_type'],options=g.get('choice_list',[]),commands=commands,
                       rows=rows,keys=json.loads((root/'keys').read_bytes()),
                       deck=[[c['id'],c['upgrades']] for c in g['deck']],
                       relics=[[r['id'],r['counter']] for r in g['relics']],
                       belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']])
            last=state
            if cfg.get('paint_trial') and (root/'paint-receipt').exists():
                state['paint_random']=json.loads((root/'paint-receipt').read_bytes())
            if not cfg['chest'] and len(events)<3:
                if (g['screen_type']!='EVENT' or screen.get('event_id')!='Wheel of Change'
                    or 'choose' not in commands or not state['options']
                    or events and events[-1]['options']==state['options']
                    or len(events)==2 and state['options']!=['prize!']):continue
                events.append(dict(state,sent='choose 0'))
                save('running',state)
                print('choose 0',flush=True)
                deadline=time.monotonic()+45
                continue
            if not states:
                kinds=[r['reward_type'] for r in rows]
                if g['screen_type']!='COMBAT_REWARD' or kinds!=cfg['physical'] or 'choose' not in commands:continue
                idx=kinds.index(command)
                state['sent']='choose '+str(idx)
                states.append(state)
                save('running',state)
                print(state['sent'],flush=True)
                deadline=time.monotonic()+40
            else:
                save('running',state)
                if command=='RELIC' and len(state['relics'])!=len(states[0]['relics'])+1:continue
                if command=='SAPPHIRE_KEY' and not state['keys'][2]:continue
                if any(r['reward_type'] in ('RELIC','SAPPHIRE_KEY') for r in rows):continue
                states.append(state)
                save('settled',state)
                return
    save('incomplete',last)
if __name__=='__main__':run(Path(sys.argv[1]))
