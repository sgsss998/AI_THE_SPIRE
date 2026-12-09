from pathlib import Path
import json,sys,tempfile
from .capture import HERE,files
from .original import peer_source
from ..event_deck_selection.live import run


def trial(i):
    path=HERE/f'INPUT_{i}.json';data=files.read(path);seed=data['job']['seed']
    def prepare(root,display):
        (root/'start').write_text(json.dumps({k:data[k] for k in ('seed','before','pools','layout','rng')}|
                                             dict(display=display,claim='RELIC')))
        return ['-Dr7.closedChest='+str(root)]
    text=peer_source()
    old="            elif sent=='GOLD':"
    addition="""            elif sent=='RELIC' and screen=='GRID':
                offered=data.get('cards') or data.get('grid') or []
                if not offered or 'choose' not in cmds:continue
                now['offered']=[[c['id'],c['upgrades']] for c in offered]
                cmd='choose 0';sent='grid'
            elif sent in ('grid','confirm'):
                if screen=='GRID' and 'confirm' in cmds and sent=='grid':
                    cmd='confirm';sent='confirm'
                else:
                    sampled=root/'bottled'
                    if not sampled.exists() or screen=='GRID':continue
                    try:bottled=json.loads(sampled.read_bytes())
                    except (FileNotFoundError,json.JSONDecodeError):continue
                    if len(bottled)!=1:continue
                    now['bottled']=bottled;rows.append(now);save('settled');return
"""
    assert text.count(old)==1
    text=text.replace(old,addition+old).replace("data=g['screen_state']","data=g.get('screen_state') or {}")
    with tempfile.TemporaryDirectory() as tmp:
        peer=Path(tmp)/'peer.py';peer.write_text(text)
        result=run(seed,f'closed-grid-{i}',[HERE/'ClosedChest.java',HERE/'BottleTrace.java'],peer,prepare)
        result.update(index=i,initial_state_sha256=files.sha(path),chosen='RELIC_AND_GRID',controller_sha256=files.sha(peer))
    if not result['rows'][-1].get('bottled'):raise ValueError('Missing physical bottled card')
    files.write(HERE/f'ORIGINAL_{i}_GRID.json',result)
    print(i,result['rows'][-1]['bottled'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):trial(i)
