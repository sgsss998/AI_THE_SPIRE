import json,sys
from . import source
from ..event_deck_selection import live
from ... import campaign
PREFIX=('play','spin','prize')
SCRIPTS={'first':['physical1','confirm'],'second':['physical2','confirm'],'upgraded':['physical1','undo','physical12','confirm'],
         'last':['deny_cancel','deny_confirm','deny_past_end','physical20','confirm']}
def run(name):
    h=source.HERE;file=h/'SOURCE.json';d=campaign.read(file)
    before=next(r for r in d['before'] if r['event']==[1,0,3,55])
    specs=campaign.read(h.parent/'registered_bandit_mask_loot'/'ORIGINAL_HOOKS.json')['relics']
    cls={r['id']:r['cls'] for r in specs.values()}
    script=[*PREFIX,*SCRIPTS[name],'leave']
    cfg=dict(seed=d['job']['seed'],stats=before['stats'],keys=before['keys'],belt=before['belt'],held=[[cls[k],n+1] for k,n in before['held']],
        deck=[c[:2] for c in before['master']],refs=[0]*3,rng=list(map(str,before['rng'])),event='shrines.GremlinWheelGame',script=script)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.wheeltrace='+str(root/'trace')]
    out=live.run(cfg['seed'],'registered-wheel-'+name,[h.parent/'event_deck_selection'/'EventPosition.java',h/'WheelTrace.java'],h/'peer.py',prepare)
    out.pop('last',None);out.update(source_input=campaign.sha(file),peer=campaign.sha(h/'peer.py'),script=script)
    campaign.write(h/f'RETAIL_{name}.json',out);print(name,len(out['rows']),out['denied'],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or SCRIPTS:run(name)
