"""Record settled outcomes and operate the actual original Leave / potion controls."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    cfg=json.loads((root/'plan').read_bytes());channel=selectors.DefaultSelector();channel.register(sys.stdin,selectors.EVENT_READ)
    buf=b'';rows=[];errors=[];started=False;sent=0;stage=0;previous=None;last=None;time_limit=time.monotonic()+135
    def write(status):
        tmp=root/'part';tmp.write_text(json.dumps(dict(status=status,rows=rows,errors=errors,last=last)));tmp.replace(root/'result')
    def send(row,command):
        rows.append(dict(row,command=command));write('running');print(command,flush=True)
    print('ready',flush=True)
    while time.monotonic()<time_limit:
        if time.monotonic()-sent>.3:print('state',flush=True);sent=time.monotonic()
        if not channel.select(.12):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:raw=json.loads(line)
            except ValueError:continue
            if raw.get('error'):
                errors.append(raw['error']);write('running');continue
            if not raw.get('ready_for_command'):continue
            cmds=raw.get('available_commands',[])
            if not raw.get('in_game'):
                if not started and 'start' in cmds:started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            g=raw['game_state'];ui=g['screen_type'];ss=g.get('screen_state',{})
            if g['floor']!=cfg['stats'][3]:continue
            row=dict(screen=ui,event=ss.get('event_id'),options=ss.get('options',[]),belt=[[w['id'],w['can_use'],w['can_discard']] for w in g['potions']],
                     hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],deck=[[c['id'],c['upgrades'],c['uuid']] for c in g['deck']],
                     relics=[[r['id'],r['counter']] for r in g['relics']],commands=cmds)
            last=row
            if not stage:
                idx=cfg['option']
                if ui!='EVENT' or ss.get('event_id')!=cfg['name'] or len(row['options'])<=idx:continue
                assert not row['options'][idx]['disabled'] and 'choose' in cmds
                send(row,'choose '+str(idx));stage=1;continue
            if stage==1:
                if ui!='EVENT' or len(row['options'])!=1 or row['options'][0]['label'].lower()!='leave':continue
                if cfg['name']=='Big Fish' and len(row['relics'])<=len(cfg['held']):continue
                if len(row['deck'])<cfg['min_deck']:continue
                if row!=previous:previous=row;continue
                slot=cfg['drop']
                if slot is not None:
                    assert 'potion' in cmds and row['belt'][slot][2]
                    if not row['belt'][slot][1]:
                        send(row,'potion use '+str(slot));stage=2;continue
                    send(row,'potion discard '+str(slot));stage=3;continue
                send(row,'choose 0');stage=4;continue
            if stage==2 and errors:
                slot=cfg['drop'];assert row['belt'][slot][0]!='Potion Slot'
                send(row,'potion discard '+str(slot));stage=3;continue
            if stage==3:
                if row['belt'][cfg['drop']][0]!='Potion Slot':continue
                assert ui=='EVENT' and len(row['options'])==1;send(row,'choose 0');stage=4;continue
            if stage==4 and ui=='MAP':
                rows.append(dict(row,command=None));write('settled');return
    write('incomplete')
if __name__=='__main__':run(Path(sys.argv[1]))
