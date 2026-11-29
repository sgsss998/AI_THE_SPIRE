import sys,json,os,selectors,time
from pathlib import Path

def go(root):
    plan=json.loads((root/'plan').read_bytes());rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];last=None;sent=False;advanced=False;started=False;asked=0;deadline=time.monotonic()+105
    def send(v):print(v,flush=True)
    def save(state):
        z=root/'result.tmp';out=dict(status=state,rows=rows,last=last)
        if state=='settled':
            source=next((root/'oracle').rglob('native_oracle.jsonl'))
            original=[json.loads(line) for line in source.read_bytes().splitlines() if line.endswith(b'}')]
            out['states']=[x for x in original if x['kind']=='native_state' and len((x['data'].get('payload') or {}).get('monsters',[]))==9]
            out['callbacks']=[x for x in original if x['kind']=='native_card_invoked' and x['data'].get('card',{}).get('id')=='Dash']
            wanted={r['raw']['capture_alignment']['capture_id'] for r in rows}
            out['captures']=[x for x in original if x['kind']=='native_capture' and x['data']['capture_id'] in wanted]
            if len(out['captures'])!=2 or len(out['callbacks'])!=1:return
        z.write_text(json.dumps(out));z.replace(root/'result')
    send('ready')
    while time.monotonic()<deadline:
        if time.monotonic()-asked>1.2:send('state');asked=time.monotonic()
        if not rd.select(.2):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:m=json.loads(line)
            except ValueError:continue
            g=m.get('game_state') or {};cb=g.get('combat_state') or {};last=dict(ready=m.get('ready_for_command'),screen=g.get('screen_type'),count=len(cb.get('monsters',[])),hand=[(c['id'],c['upgrades']) for c in cb.get('hand',[])],commands=m.get('available_commands'),reason=m.get('error'),wave=(root/'wave').exists(),advanced=advanced,installed=(root/'install-hand').exists(),alignment=m.get('capture_alignment'));save('running')
            if not m.get('ready_for_command'):continue
            if not m.get('in_game'):
                if not started and 'start' in m.get('available_commands',[]):send('start THE_SILENT 20 '+plan['display']);started=True
                continue
            native=m['game_state'];cb=native.get('combat_state') or {};actors=cb.get('monsters') or []
            if len(actors)==7 and not advanced and (root/'wave').exists():
                tmp=root/'cmd.tmp';tmp.write_text('7');tmp.replace(root/'advance');advanced=True;continue
            if len(actors)!=9 or 'play' not in m.get('available_commands',[]):continue
            if not (root/'install-hand').exists():(root/'install-hand').touch();continue
            hand=[[c['id'],int(c['upgrades'])] for c in cb['hand']]
            if not (root/'native-menu').exists():continue
            rights=json.loads((root/'native-menu').read_bytes())
            if rights['hand_uuids']!=[c['uuid'] for c in cb['hand']]:continue
            if not sent:
                if hand!=plan['hand']:continue
                cmd='play 1 4';rows.append(dict(native=native,commands=m['available_commands'],input=cmd,raw=m,card_rights=rights));save('running');send(cmd);sent=True;continue
            if len(hand)==len(plan['hand'])-1:
                rows.append(dict(native=native,commands=m['available_commands'],input=None,raw=m,card_rights=rights));save('settled');return
    save('unmatched')
if __name__=='__main__':go(Path(sys.argv[1]))
