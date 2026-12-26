from . import source
from ..event_deck_selection import live
import json,sys
PLANS={2505:{'all':(1,2,0),'skip':(),'one':(2,)},3515:{'all':(2,0,1),'skip':(),'one':(0,)},4151:{'all':(0,2,1),'skip':(),'one':(1,),'reconsider':(1,)}}
def run(i,label):
    h=source.HERE;file=h/f'INPUT_{i}.json';d=source.campaign.read(file);cfg=d['opening']
    def prepare(root,display):
        plan=dict(cfg,display=display,seed=d['job']['seed'],order=PLANS[i][label],warn=label in ('skip','reconsider'));(root/'plan').write_text(json.dumps(plan))
        return ['-Dr7.bell='+str(root)]
    r=live.run(d['job']['seed'],f'registered-bell-{i}-{label}',[h/'BellRoom.java'],h/'peer.py',prepare)
    r.pop('last',None);r.update(input=source.campaign.sha(file),peer=source.campaign.sha(h/'peer.py'),order=PLANS[i][label],warn=label in ('skip','reconsider'))
    source.campaign.write(h/f'RETAIL_{i}_{label}.json',r)
    print(i,label,len(r['rows']),r['rows'][-1]['stats'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:2] or source.CASES):
        for name in sys.argv[2:] or PLANS[i]:run(i,name)
