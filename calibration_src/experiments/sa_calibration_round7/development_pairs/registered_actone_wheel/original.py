"""Original wheel with registered deck, relics, seed and pre-spin misc RNG."""
import json,sys
from . import source
from ..event_deck_selection import live
from ..registered_wheel_removal import source as old
from ..registered_paid_removals import original as paid

SCRIPTS={'act1_curse':(3064,['physical1','undo','physical13','confirm']),
         'act1_second':(3064,['deny_cancel','deny_past_end','physical2','confirm']),
         'act2_tail':(2166,['physical1','undo','physical22','confirm'])}
def run(name):
    i,actions=SCRIPTS[name];h=source.HERE;io=source.campaign;file=h/f'SOURCE_{i}.json';d=io.read(file);before=d['start']
    spec=io.read(h.parent/'registered_bandit_mask_loot'/'ORIGINAL_HOOKS.json')['relics'];cls={x['id']:x['cls'] for x in spec.values()};cls['Du-Vu Doll']='DuVuDoll'
    script=['play','spin','prize',*actions,'leave']
    cfg=dict(seed=str(d['job']['seed']),stats=before['stats'],keys=before['keys'],belt=before['belt'],held=[[cls[k],n+1] for k,n in before['held']],
        deck=[c[:2] for c in before['master']],refs=[0]*3,rng=list(map(str,before['rng'])),event='shrines.GremlinWheelGame',script=script)
    dest=h/f'RETAIL_{name}.json'
    if dest.exists():assert io.read(dest)['input']==io.sha(file);return
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.wheeltrace='+str(root/'trace')]
    data=live.run(d['job']['seed'],'wheel-floor-'+name,[h.parent/'event_deck_selection'/'EventPosition.java',old.HERE/'WheelTrace.java'],old.HERE/'peer.py',setup)
    data.pop('last',None);data.update(input=io.sha(file),peer=io.sha(old.HERE/'peer.py'),script=script);io.write(dest,data)
    print(name,[r['op'] for r in data['rows'][:-1]],data['rows'][-1]['held'],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or SCRIPTS:run(name)
