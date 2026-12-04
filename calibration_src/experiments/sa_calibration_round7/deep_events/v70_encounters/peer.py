import os,json,sys,selectors,time
from pathlib import Path
def run(folder):
    root=Path(folder);cfg=json.loads((root/'inputs').read_text());i=-1;rows=[];last=None;asked=0;deadline=time.monotonic()+80
    def save(status):
        f=root/'state.tmp';f.write_text(json.dumps(dict(status=status,index=i,rows=rows,last=last)));f.replace(root/'state')
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ);buf=bytearray();print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.2:print('state',flush=True);asked=time.monotonic()
        if not rd.select(.13):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,left=buf.partition(b'\n');buf=bytearray(left)
            try:r=json.loads(line)
            except ValueError:continue
            if not r.get('ready_for_command'):continue
            if i<0:
                if not r.get('in_game') and 'start' in r['available_commands']:print('start THE_SILENT 20 '+cfg['display'],flush=True);i=0
                continue
            if not r.get('in_game'):continue
            g=r['game_state'];s=g.get('screen_state',{});cards=lambda group:[[c['uuid'],c['id'],c['upgrades']] for c in group]
            last=dict(event=s.get('event_id'),screen=g['screen_type'],choices=g.get('choice_list'),commands=r['available_commands'],hp=g['current_hp'],gold=g['gold'],deck=cards(g['deck']),shown=cards(s.get('cards',[])),selected=cards(s.get('selected_cards',[])),relics=[[z['id'],z.get('counter')] for z in g['relics']],potions=[z['id'] for z in g['potions']])
            save('running');op=None
            if i==0:
                if s.get('event_id')!=cfg['event_id'] or len(g['choice_list'])!=cfg['count']:continue
                op='choose '+str(cfg['slot'])
            elif cfg['kind']=='augmenter' and i<5:
                if last['screen']!='GRID' or len(last['selected'])!=int(i in (2,4)):continue
                ref=rows[0]['deck'][cfg['first'] if i<4 else cfg['second']]
                if i>1 and last['selected']!=([rows[0]['deck'][cfg['first']]] if i in (2,4) else []):continue
                op='choose '+str(last['shown'].index(ref))
            elif last['screen']=='EVENT' and g['choice_list']==['leave']:
                if cfg['kind']=='augmenter' and (len(last['deck'])!=len(rows[0]['deck'])-1 or ['Omamori',1] not in last['relics']):continue
                if cfg['kind']=='goop' and (last['hp'],last['gold'])!=(35,47):continue
                rows.append(last);save('settled');return
            if op:
                last['sent']=op;rows.append(last);time.sleep(.33);print(op,flush=True);i+=1;deadline=time.monotonic()+30
    save('unmatched')
if __name__=='__main__':run(sys.argv[1])
