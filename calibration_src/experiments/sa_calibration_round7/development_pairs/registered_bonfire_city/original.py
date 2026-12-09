import json,sys
from . import source
from ..event_deck_selection import live
from ... import campaign
SCRIPTS={'special':['physical21','undo','physical22','confirm'],'basic':['deny_cancel','deny_past_end','physical2','confirm'],
         'common':['physical14','confirm'],'uncommon':['physical13','confirm'],'rare':['physical17','confirm'],
         'registered_pick':['physical20','confirm']}
def run(name):
    p=source.HERE;spec=campaign.read(p.parent/'registered_bandit_mask_loot'/'ORIGINAL_HOOKS.json')['relics']
    classes={z['id']:z['cls'] for z in spec.values()};src=p/'CASE.json';case=campaign.read(src);v=case['after']
    script=['intro','offer',*SCRIPTS[name],'leave']
    cfg=dict(seed=str(case['job']['seed']),stats=v['stats'],keys=v['keys'],belt=v['belt'],rng=list(map(str,v['rng'])),
             held=[[classes[k],n+1] for k,n in v['held']],deck=[c[:2] for c in v['master']],refs=[0]*3,event='shrines.Bonfire',id='Bonfire Elementals',script=script)
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.bonfiretrace='+str(root/'trace')]
    file=p/f'RETAIL_{name}.json'
    if file.exists():assert campaign.read(file)['input']==campaign.sha(src);return
    out=live.run(case['job']['seed'],'city-bonfire-'+name,[p.parent/'event_deck_selection'/'EventPosition.java',p/'BonfireTrace.java'],p/'peer.py',setup)
    out.pop('last',None);out.update(input=campaign.sha(src),peer=campaign.sha(p/'peer.py'),script=script);campaign.write(file,out)
    print(name,len(out['rows']),out['rows'][-1]['stats'],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or SCRIPTS:run(name)
