"""Ask the original command parser about the three actual corpse positions, then play on a live actor."""
import json,os,selectors,sys,time
from pathlib import Path

def play(root):
    plan=json.loads((root/'plan').read_bytes());rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];opened=False;asked=0;pending=None;first=None;limit=time.monotonic()+100;last=None
    def send(cmd):print(cmd,flush=True)
    def save(status):
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last)));tmp.replace(root/'result')
    send('ready')
    while time.monotonic()<limit:
        if time.monotonic()-asked>1.3:send('state');asked=time.monotonic()
        if not rd.select(.15):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:m=json.loads(line)
            except ValueError:continue
            if m.get('error') and pending is not None:
                rows.append(dict(target=pending,error=m['error']));pending=None;send('state');continue
            if not m.get('in_game'):
                if not opened and 'start' in m.get('available_commands',[]):send('start THE_SILENT 20 '+plan['display']);opened=True
                continue
            c=m['game_state'].get('combat_state') or {};actors=c.get('monsters',[]);hand=c.get('hand',[])
            if len(actors)!=7 or not m.get('ready_for_command') or not (root/'objects').is_file():continue
            last=dict(hp=[a['current_hp'] for a in actors],hand=[a['id'] for a in hand]);save('running')
            if first is None:first=last
            if pending==6 and last['hp']!=first['hp']:
                rows.append(dict(target=6,after=last,before=first));save('settled');return
            if pending is not None:
                # Some original versions send the rejection as a regular ready snapshot. Preserve it as such.
                if pending!=6 and time.monotonic()-sent_at>3 and last==first:
                    rows.append(dict(target=pending,after=last,before=first,unchanged=True));pending=None
                else:continue
            if len(rows)>3:continue
            pos=[2,4,5,6][len(rows)]
            idx=next((i for i,a in enumerate(hand) if a['id']=='Strike_G' and a['is_playable']),None)
            if idx is None or 'play' not in m['available_commands']:continue
            pending=pos;sent_at=time.monotonic();send(f'play {idx+1} {pos}')
    save('incomplete')
if __name__=='__main__':play(Path(sys.argv[1]))
