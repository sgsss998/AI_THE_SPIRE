import json,sys,time,os,selectors
from pathlib import Path
def main(folder):
    root=Path(folder);cfg=json.loads((root/'inputs').read_text());i=-1;rows=[];last=None;asked=0;deadline=time.monotonic()+78
    def save(status):
        f=root/'out.tmp';f.write_text(json.dumps(dict(status=status,index=i,rows=rows,last=last)));f.replace(root/'out')
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.5:print('state',flush=True);asked=time.monotonic()
        if not rd.select(.1):continue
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
            g=r['game_state'];v=g.get('screen_state',{})
            data=dict(floor=g['floor'],screen=g['screen_type'],commands=r['available_commands'],choices=g.get('choice_list',[]),deck=[[c['uuid'],c['id'],c['upgrades']] for c in g['deck']],held=[(z['id'],z['counter']) for z in g['relics']],hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],event=v.get('event_id'),rewards=v.get('rewards',[]))
            last=data;save('running')
            if i==0:
                if data['screen']!='EVENT' or data['event']!='Wheel of Change' or not data['choices']:continue
                command='choose 0'
            elif i==1:
                if data['screen']!='EVENT' or data['event']!='Wheel of Change' or not data['choices'] or data['choices']==rows[0]['choices']:continue
                command='choose 0'
            elif i==2:
                if data['screen']!='EVENT' or data['choices']!=['prize!']:continue
                command='choose 0'
            elif i==3:
                if data['screen']!='COMBAT_REWARD' or not data['rewards']:continue
                command='choose 0' if cfg['claim'] else 'proceed'
            elif i==4 and cfg['claim']:
                if data['screen']!='COMBAT_REWARD' or len(data['held'])!=len(rows[0]['held'])+1 or data['rewards']:continue
                command='proceed'
            elif i==(5 if cfg['claim'] else 4):
                if data['screen']!='EVENT' or data['choices']!=['leave']:continue
                command='choose 0'
            else:
                if data['screen'] not in ('MAP','NONE') or data['screen']=='NONE' and 'proceed' not in data['commands']:continue
                rows.append(data);save('settled');return
            data['sent']=command;rows.append(data);time.sleep(.35);print(command,flush=True);i+=1;deadline=time.monotonic()+48;save('running')
    save('unmatched')
if __name__=='__main__':main(sys.argv[1])
