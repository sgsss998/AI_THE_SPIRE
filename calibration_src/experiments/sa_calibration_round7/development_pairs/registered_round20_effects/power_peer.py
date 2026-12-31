import json,os,selectors,sys,time
from pathlib import Path
# SHARED_SIGNATURE
def run(root):
    cfg=json.loads((root/'plan').read_text());rows=cfg['prefix'];mode=cfg['mode'];i=0;started=False;armed=False;sent=False;buf=b'';before=None
    s=selectors.DefaultSelector();s.register(sys.stdin,selectors.EVENT_READ);deadline=time.monotonic()+130;poll=0
    def finish(status,q=None):
        p=root/'result.tmp';ph=root/'phases';snap=[json.loads(x) for x in ph.read_bytes().splitlines() if x.endswith(b'}')] if ph.exists() else []
        p.write_text(json.dumps(dict(status=status,prefix=i,mode=mode,before=before,after=q,phases=snap)));p.replace(root/'result')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>=poll:print('state',flush=True);poll=time.monotonic()+(.2 if i==len(rows) else .9)
        if not s.select(.1):continue
        data=os.read(sys.stdin.fileno(),65536)
        if not data:break
        buf+=data
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:q=json.loads(line)
            except ValueError:continue
            if q.get('error'):return finish('rejected',q)
            if not q.get('ready_for_command'):continue
            if not q.get('in_game'):
                if not started and 'start' in q['available_commands']:started=True;print('start THE_SILENT 20 '+cfg['display'],flush=True)
                continue
            if i<len(rows):
                if signature(q)!=signature(rows[i]['before']['raw']):continue
                print(rows[i]['command'],flush=True);i+=1;deadline=time.monotonic()+120;continue
            if not armed:
                if signature(q)!=signature(rows[-1]['after']['raw']):continue
                before=q;(root/'armed').write_bytes(b'1');armed=True;continue
            g=q['game_state'];b=g.get('combat_state',{})
            if mode!='draw' and not sent and (root/'accepted').exists() and g['screen_type']=='NONE':
                sent=True;print('end',flush=True);continue
            if (root/'done').exists() and g['screen_type']=='NONE' and (len(b['hand'])==5 if mode=='draw' else b['turn']==7):
                return finish('settled',q)
    finish('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
