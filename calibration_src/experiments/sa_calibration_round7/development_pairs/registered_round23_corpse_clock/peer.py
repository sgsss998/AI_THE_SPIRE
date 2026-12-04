import sys,os,json,time,selectors
from pathlib import Path
# SHARED_SIGNATURE
def run(root):
    cfg=json.loads((root/'plan').read_bytes());seq=cfg['rows'];mode=cfg['mode'];pos=0;started=False;held=set();waiting=None
    sel=selectors.DefaultSelector();sel.register(sys.stdin,selectors.EVENT_READ);buf=b'';states={};last={};mark=root/'armed';out=root/'updates'
    deadline=time.monotonic()+125;poll=0
    def frames():
        return [json.loads(x) for x in out.read_bytes().splitlines() if x.endswith(b'}')] if out.exists() else []
    def save(status):
        result=dict(status=status,prefix=pos,states=states,updates=frames(),last=last,rows=[])
        tmp=root/'result.tmp';tmp.write_text(json.dumps(result));tmp.replace(root/'result')
    def record(key,q,frame):
        states[key]=dict(raw=q,frame=frame)
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()>=poll:
            print('state',flush=True);poll=time.monotonic()+(.10 if mark.exists() else .65)
        if not sel.select(.1):continue
        buf+=os.read(sys.stdin.fileno(),65536)
        while b'\n' in buf:
            l,_,buf=buf.partition(b'\n')
            try:q=json.loads(l)
            except ValueError:continue
            if q.get('error'):last={'error':q['error']};return save('error')
            if not q.get('ready_for_command'):continue
            if not q.get('in_game'):
                if not started and 'start' in q['available_commands']:
                    print('start THE_SILENT 20 '+cfg['display'],flush=True);started=True
                continue
            target=seq[pos]['before']['raw'] if pos<len(seq) else seq[-1]['after']['raw']
            if signature(target)!=signature(q):
                last={'at':pos+1,'diff':[k for k,(a,b) in enumerate(zip(signature(target),signature(q))) if a!=b]}
                continue
            window=('louse' if 91<=pos<=93 else 'thief' if 112<=pos<=114 else 'end' if 130<=pos<=132 else '')
            if window:
                if not mark.exists() or mark.read_text()!=window:
                    mark.write_text(window);continue
                observed=frames()
                if not observed or observed[-1]['mark']!=window:continue
                now=observed[-1]['frame']
                if waiting is not None:
                    start,limit,label=waiting
                    if now<start+limit:continue
                    record(label+'_'+str(pos+1),q,now);waiting=None
                name='before_'+str(pos+1) if pos<len(seq) else 'terminal'
                if name not in states:record(name,q,now)
                if pos in (92,113) and mode in ('hold','split'):
                    assert 'wait' in q['available_commands']
                    if mode=='split' and (pos,'landing') not in held:
                        held.add((pos,'landing'));waiting=(now,20,'landing');print('wait 20',flush=True);continue
                    if (pos,'elapsed') not in held:
                        held.add((pos,'elapsed'));waiting=(now,125,'elapsed');print('wait 120',flush=True);continue
            elif mark.exists():mark.unlink()
            if pos==len(seq):return save('settled')
            cmd=seq[pos]['command'];pos+=1;print(cmd,flush=True);deadline=time.monotonic()+90
    save('timeout')
if __name__=='__main__':run(Path(sys.argv[1]))
