"""Click the original mandatory two-card picker, including deselecting the exact first instance."""
import json,sys,time,os,selectors
from pathlib import Path

def run(folder):
    root=Path(folder);cfg=json.loads((root/'inputs').read_text());i=-1;rows=[];last=None;asked=0;deadline=time.monotonic()+70
    def save(status):
        f=root/'out.tmp';f.write_text(json.dumps(dict(status=status,index=i,rows=rows,last=last)));f.replace(root/'out')
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.3:print('state',flush=True);asked=time.monotonic()
        if not rd.select(.15):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,rest=buf.partition(b'\n');buf=bytearray(rest)
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            if i<0:
                if not r.get('in_game') and 'start' in r['available_commands']:print('start THE_SILENT 20 '+cfg['display'],flush=True);i=0
                continue
            if not r.get('in_game'):continue
            g=r['game_state'];v=g.get('screen_state',{});cards=lambda ls:[[c['uuid'],c['id'],c['upgrades']] for c in ls]
            data=dict(floor=g['floor'],screen=g['screen_type'],commands=r['available_commands'],choices=g['choice_list'],deck=cards(g['deck']),shown=cards(v.get('cards',[])),selected=cards(v.get('selected_cards',[])),num=v.get('num_cards'),confirm=v.get('confirm_up'),cancel=v.get('can_cancel'),event=v.get('event_id'))
            last=data;save('running')
            if i==0:
                if g['screen_type']!='EVENT' or data['event']!='Drug Dealer' or len(g['choice_list'])!=3:continue
                command='choose 1'
            elif i<5:
                if data['screen']!='GRID' or len(data['selected'])!=int(i in (2,4)):continue
                if i>1 and data['selected']!=([rows[0]['deck'][cfg['first']]] if i in (2,4) else []):continue
                ref=rows[0]['deck'][cfg['first'] if i<4 else cfg['second']]
                targets=[j for j,c in enumerate(data['shown']) if c[0]==ref[0]]
                if len(targets)!=1:raise RuntimeError('physical target lost')
                command='choose '+str(targets[0])
            else:
                if data['screen']!='EVENT' or g['choice_list']!=['leave'] or len(data['deck'])!=len(rows[0]['deck']):continue
                rows.append(data);save('settled');return
            data['sent']=command;rows.append(data);time.sleep(.35);print(command,flush=True);i+=1;deadline=time.monotonic()+30;save('running')
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
