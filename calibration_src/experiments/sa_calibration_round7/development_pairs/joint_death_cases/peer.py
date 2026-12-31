"""Submit a real end-turn, then hit the two new children and the surviving large in retail order."""
import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    p=json.loads((root/'plan').read_bytes());s=selectors.DefaultSelector();s.register(sys.stdin,selectors.EVENT_READ)
    spike=p['index']==566;before=[22,0,56] if spike else [46,0,11]
    target=[0,2,4] if spike else [0,1,4]
    data=bytearray();rows=[];asked=0;started=False;last={};deadline=time.monotonic()+125
    def save(status):
        t=root/'out.tmp';t.write_text(json.dumps(dict(status=status,rows=rows,last=last)));t.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>.6:print('state',flush=True);asked=time.monotonic()
        if not s.select(.15):continue
        data.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in data:
            line,_,data=data.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):last=q['error'];save('failed');return
            if not q.get('ready_for_command'):continue
            rights=q['available_commands']
            if not q.get('in_game'):
                if not started and 'start' in rights:print('start THE_SILENT 20 '+p['display'],flush=True);started=True
                continue
            g=q['game_state'];c=g.get('combat_state') or {};actors=c.get('monsters',[])
            hp=[m['current_hp'] for m in actors]
            view=dict(player_hp=g['current_hp'],block=c.get('player',{}).get('block'),energy=c.get('player',{}).get('energy'),
                powers=c.get('player',{}).get('powers'),actors=[{k:m.get(k) for k in ('id','current_hp','max_hp','block','intent','move_base_damage','move_adjusted_damage','move_hits','is_gone','half_dead','powers')} for m in actors],
                hand=[(a['id'],a['uuid']) for a in c.get('hand',[])],turn=c.get('turn'),rights=rights)
            last=view
            if not rows:
                if hp!=before or 'end' not in rights or view['hand'][0][0]!='Slimed':continue
                cmd='end'
            elif len(rows)==1:
                if len(hp)!=5 or 'play' not in rights or view['energy']!=3:continue
                cmd='play 1 '+str(target[0])
            else:
                used=len(rows)-1
                if len(hp)!=5 or view['energy']!=3-used:continue
                if used==3:rows.append(view);save('settled');return
                cmd='play 1 '+str(target[used])
            rows.append(dict(view,command=cmd));save('running');print(cmd,flush=True)
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
