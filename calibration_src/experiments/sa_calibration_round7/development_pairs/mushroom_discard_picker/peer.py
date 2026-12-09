"""Collect original stable states and each command around the Liquid Memories grid."""
import json,os,selectors,sys,time
from pathlib import Path
def run(root):
    p=json.loads((root/'plan').read_bytes());sel=selectors.DefaultSelector();sel.register(sys.stdin,selectors.EVENT_READ)
    rows=[];buf=bytearray();start=False;asked=0;last={};deadline=time.monotonic()+140
    def save(status):
        t=root/'out.tmp';t.write_text(json.dumps(dict(status=status,rows=rows,last=last)));t.replace(root/'result')
    def cards(pile):return [(z['id'],z['uuid'],z['cost'],z['upgrades']) for z in pile]
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-asked>.6:print('state',flush=True);asked=time.monotonic()
        if not sel.select(.15):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):last=q['error'];save('failed');return
            if not q.get('ready_for_command'):continue
            rights=q['available_commands']
            if not q.get('in_game'):
                if not start and 'start' in rights:print('start THE_SILENT 20 '+p['display'],flush=True);start=True
                continue
            g=q['game_state'];c=g.get('combat_state') or {};m=c.get('monsters',[])
            if len(m)!=3 or any(a['id']!='FungiBeast' for a in m):continue
            u=g['screen_state'];pl=c['player']
            row=dict(hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],energy=pl['energy'],block=pl['block'],powers=pl['powers'],
                enemies=[{k:a[k] for k in ('id','current_hp','max_hp','block','powers','intent','is_gone')} for a in m],
                belt=[(a['id'],a['can_use'],a['can_discard']) for a in g['potions']],relics=[(a['id'],a['counter']) for a in g['relics']],
                hand=cards(c['hand']),discard=cards(c['discard_pile']),draw=cards(c['draw_pile']),exhaust=cards(c['exhaust_pile']),
                grid=cards(u.get('cards',[])),flags={k:u[k] for k in u if k not in ('cards','selected_cards')},rights=rights,ui=g['screen_type'])
            last=row;n=len(rows)
            if n==0:
                if row['hand'][0][0]!='Strike_G' or m[2]['current_hp']!=6 or len(row['discard'])!=4 or row['energy']!=1 or 'play' not in rights:continue
                cmd='play 1 2'
            elif n==1:
                if not m[2]['is_gone'] or len(row['discard'])!=5 or 'play' not in rights:continue
                cmd='play 3'
            elif n==2:
                if len(row['discard'])!=6 or row['hand'][-1][0]!='Doubt' or 'potion' not in rights:continue
                cmd='potion use 0'
            elif n==3:
                if row['ui']!='GRID' or 'choose' not in rights or len(row['grid'])!=6:continue
                cmd='choose '+str(p['position'])
            elif n==4:
                if row['ui']!='NONE' or 'end' not in rights or len(row['discard'])!=5 or len(row['hand'])!=4:continue
                if p['position'] not in (3,4):
                    rows.append(row);save('settled');return
                cmd='play 4 '+str(p['position']-3)
            else:
                if row['ui']!='NONE' or 'end' not in rights or len(row['discard'])!=6 or len(row['hand'])!=3:continue
                rows.append(row);save('settled');return
            rows.append(dict(row,command=cmd));save('running');print(cmd,flush=True)
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
