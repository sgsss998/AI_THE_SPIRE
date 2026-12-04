"""Finish the split in the original game and play a real Strike on the requested live physical target."""
import json,selectors,os,sys,time
from pathlib import Path
def run(root):
    cfg=json.loads((root/'plan').read_bytes());rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ)
    started=False;split=False;restore=False;rows=[];last=None;buf=bytearray();ask=0
    def save(status,reason=None):
        path=root/'doc.tmp';path.write_text(json.dumps(dict(status=status,reason=reason,rows=rows,last=last)));path.replace(root/'result')
    print('ready',flush=True);until=time.monotonic()+100
    while time.monotonic()<until:
        if time.monotonic()>ask:print('state',flush=True);ask=time.monotonic()+.7
        if not rd.select(.15):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('error'):return save('failed',r['error'])
            if not r.get('ready_for_command'):continue
            rights=r['available_commands']
            if not r.get('in_game'):
                if not started and 'start' in rights:started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            g=r['game_state'];c=g.get('combat_state') or {};actors=c.get('monsters',[])
            if not split and len(actors)==1 and actors[0]['current_hp']==61 and 'end' in rights:
                split=True;print('end',flush=True);continue
            if split and not restore and len(actors)==3 and 'play' in rights:
                restore=True;(root/'restore').write_text('actual split');print('state',flush=True);continue
            if not (root/'object').exists():continue
            if g['screen_type']=='GAME_OVER' and len(rows)==4:
                rows.append(dict(ui=g['screen_type'],hp=g['current_hp'],outcome=g['screen_state'],rights=rights,actors=actors,player=c.get('player'),objects=json.loads((root/'object').read_bytes())))
                return save('settled')
            if 'end' not in rights:continue
            obj=json.loads((root/'object').read_bytes())
            if [x['uuid'] for x in c['hand']]!=[x[2] for x in obj['hand']]:continue
            last=dict(actors=[{k:m.get(k) for k in ('id','current_hp','max_hp','block','intent','move_id','move_base_damage','move_adjusted_damage','is_gone','powers')} for m in actors],
                      hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],turn=c['turn'],player=c['player'],objects=obj,rights=rights)
            if not rows:
                if len(actors)!=3 or actors[0]['current_hp']!=23 or len(c['hand'])!=4:continue
                cmd='end'
            elif len(rows)==1:
                if len(actors)!=5 or c['turn']==rows[0]['turn'] or len(c['hand'])!=5:continue
                slot=next(i for i,c in enumerate(obj['hand']) if c[3]==14)
                cmd='play '+str(slot+1)+' '+str(cfg['target'])
            elif len(rows)==2:
                if len(c['hand'])!=4 or len(actors)!=5 or c['player']['energy']!=1:continue
                slot=next(i for i,c in enumerate(obj['hand']) if c[3]==5)
                cmd='play '+str(slot+1)+' '+str(cfg['target'])
            elif len(rows)==3:
                if len(c['hand'])!=3 or c['player']['energy']!=0:continue
                cmd='end'
            else:continue
            rows.append(dict(last,command=cmd));save('running');print(cmd,flush=True);until=time.monotonic()+40
    save('failed','timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
