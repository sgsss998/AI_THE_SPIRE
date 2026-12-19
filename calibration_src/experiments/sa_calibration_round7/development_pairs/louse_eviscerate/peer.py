import json,os,selectors,sys,time
from pathlib import Path

def run(root):
    plan=json.loads((root/'plan').read_bytes());sel=selectors.DefaultSelector();sel.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];started=False;asked=0
    def save(status,last=None):
        temp=root/'result.tmp';temp.write_text(json.dumps(dict(status=status,rows=rows,last=last)));temp.replace(root/'result')
    print('ready',flush=True);until=time.monotonic()+100
    while time.monotonic()<until:
        if time.monotonic()-asked>.8:print('state',flush=True);asked=time.monotonic()
        if not sel.select(.1):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):save('error',q['error']);return
            if not q.get('ready_for_command'):continue
            rights=q['available_commands']
            if not q.get('in_game'):
                if not started and 'start' in rights:print('start THE_SILENT 20 '+plan['display'],flush=True);started=True
                continue
            g=q['game_state'];c=g.get('combat_state') or {};mon=c.get('monsters',[])
            if len(mon)!=2 or g['screen_type']!='NONE' or 'end' not in rights:continue
            v=dict(actors=[dict(id=m['id'],hp=m['current_hp'],block=m['block'],powers=[(z['id'],z['amount']) for z in m['powers']],gone=m['is_gone']) for m in mon],
                   hand=[z['id'] for z in c['hand']],turn=c['turn'],energy=c['player']['energy'],hp=g['current_hp'],gold=g['gold'])
            if not rows:
                if v['hand']!=[z[0] for z in plan['piles'][0]] or mon[1]['current_hp']!=plan['target_hp'] or v['energy']!=3:continue
                assert mon[0]['current_hp']==12 and all(('Curl Up',11) in x['powers'] for x in v['actors'])
                cmd='play 7 1'
            elif len(rows)==1:
                if 'Eviscerate' in v['hand'] or v['energy']!=0:continue
                cmd='end'
            else:
                if v['turn']<=rows[0]['turn']:continue
                rows.append(v);save('settled');return
            rows.append(dict(v,command=cmd));save('running');print(cmd,flush=True)
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
