from pathlib import Path
import json,sys,tempfile
from .capture import HERE,CASES,files
from ..event_deck_selection.live import run

def peer_source():
    text=(HERE/'peer.py').read_text()
    old="            mark=json.loads(f.read_bytes());screen=g['screen_type'];data=g['screen_state']"
    safe="""            try:mark=json.loads(f.read_bytes())
            except (FileNotFoundError,json.JSONDecodeError):continue
            screen=g['screen_type'];data=g.get('screen_state') or {}"""
    assert text.count(old)==1
    return text.replace(old,safe)

def trial(i,target):
    path=HERE/f'INPUT_{i}.json';data=files.read(path);seed=data['job']['seed']
    def prepare(root,display):
        (root/'start').write_text(json.dumps({k:data[k] for k in ('seed','before','pools','layout','rng')}|
                                            dict(display=display,claim=target)))
        return ['-Dr7.closedChest='+str(root)]
    with tempfile.TemporaryDirectory() as tmp:
        peer=Path(tmp)/'peer.py';peer.write_text(peer_source())
        result=run(seed,f'closed-cursed-{i}-{target}',[HERE/'ClosedChest.java'],peer,prepare)
        controller=files.sha(peer)
    result.update(index=i,initial_state_sha256=files.sha(path),chosen=target,controller_sha256=controller)
    files.write(HERE/f'ORIGINAL_{i}_{target}.json',result)
    print(i,target,result['rows'][1]['deck'][-1],result['rows'][-1]['gold'],flush=True)
if __name__=='__main__':
    args=sys.argv[1:]
    for index in [int(args[0])] if args else CASES:
        for action in args[1:] if len(args)>1 else ('RELIC','SAPPHIRE_KEY'):trial(index,action)
