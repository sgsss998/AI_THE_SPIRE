"""Select the original Neow rare card, wait on Leave, then actually leave and compare physical copies."""
from pathlib import Path
import json,os,selectors,sys,time
def run(root):
    cfg=json.loads((root/'plan').read_bytes())
    rd=selectors.DefaultSelector();rd.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();rows=[];issued=False;last=None;ready=0;t=0
    def save(status):
        tmp=root/'result.tmp';samples=root/'frames'
        frames=[json.loads(line) for line in samples.read_text().splitlines() if line] if samples.exists() else []
        tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last,frames=frames)));tmp.replace(root/'result')
    print('ready',flush=True);until=time.monotonic()+85
    while time.monotonic()<until:
        if time.monotonic()-t>.6:
            print('state',flush=True);t=time.monotonic()
        if not rd.select(.1):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:raw=json.loads(line)
            except ValueError:continue
            if not raw.get('ready_for_command'):continue
            if not raw.get('in_game'):
                if not issued and 'start' in raw['available_commands']:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);issued=True
                continue
            g=raw['game_state'];opts=g.get('choice_list',[])
            last=dict(screen=g['screen_type'],options=opts,commands=raw['available_commands'],
                      deck=[[c['id'],c['upgrades'],c['uuid']] for c in g['deck']],
                      hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],
                      belt=[[p['id'],p['can_use'],p['can_discard']] for p in g['potions']])
            save('running')
            if len(rows)==0:
                if opts!=['talk']:continue
                cmd='choose 0'
            elif len(rows)==1:
                if not opts or opts[0]!='obtain a random rare card':continue
                cmd='choose 0'
            elif len(rows)==2:
                if opts!=['leave']:continue
                if not ready:ready=time.monotonic()
                if time.monotonic()-ready<2 or len(last['deck'])!=len(rows[0]['deck'])+1:continue
                cmd='choose 0'
            else:
                if last['screen']!='MAP':continue
                rows.append(last);save('settled');return
            rows.append(dict(last,sent=cmd));save('running');print(cmd,flush=True);until=time.monotonic()+40
    save('incomplete')
if __name__=='__main__':run(Path(sys.argv[1]))
