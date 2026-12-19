"""Play the box option and record the real event outcome after card effects settle."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    plan=json.loads((root/'plan').read_bytes())
    count=len(plan['deck'])
    display=plan['display'];rows=[];started=False
    reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ);buffer=b''
    asked=0;deadline=time.monotonic()+120
    def save(status):
        file=root/'result.part';file.write_text(json.dumps(dict(status=status,rows=rows)));file.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>asked:print('state',flush=True);asked=time.monotonic()+.4
        if not reader.select(.15):continue
        buffer+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):raise RuntimeError(r['error'])
            if not r.get('ready_for_command'):continue
            if not r.get('in_game'):
                if not started and 'start' in r['available_commands']:
                    started=True;print('start THE_SILENT 20 '+display,flush=True)
                continue
            g=r['game_state'];ss=g['screen_state'];ui=g['screen_type']
            if int(g['floor'])!=int(plan['stats'][3]):continue
            row=dict(screen=ui,commands=r['available_commands'],options=ss.get('options',[]),choices=g.get('choice_list',[]),
                     hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],belt=[p['id'] for p in g['potions']],
                     relics=[[x['id'],x['counter']] for x in g['relics']],
                     deck=[[c['id'],c['upgrades'],c['uuid']] for c in g['deck']])
            if not rows and ui=='EVENT' and ss.get('event_id')=='Big Fish' and len(row['options'])==3:
                assert 'choose' in row['commands'] and not row['options'][2]['disabled']
                rows.append(dict(row,command='choose 2'));save('running');print('choose 2',flush=True)
            elif len(rows)==1 and ui=='EVENT' and len(row['options'])==1 and len(row['deck'])==count+1:
                assert 'choose' in row['commands'] and not row['options'][0]['disabled']
                rows.append(dict(row,command='choose 0'));save('running');print('choose 0',flush=True)
            elif len(rows)==2 and ui=='MAP':
                rows.append(row);save('settled');return
    save('incomplete')

if __name__=='__main__':run(Path(sys.argv[1]))
