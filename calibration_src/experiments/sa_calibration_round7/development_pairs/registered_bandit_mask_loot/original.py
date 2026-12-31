"""Let Masked Bandits generate the original drop, then claim, skip or cancel by its actual positions."""
import json,sys
from . import source
from ..event_deck_selection.live import run
PLANS={
 'gold_first':['gold','mask','potion','try0','card','take0','leave'],
 'card_first':['card','back','potion','card','try0','take1','drop0','mask','gold','leave'],
 'mask_first':['mask','potion','card','take2','gold','leave'],
 'pass':['leave']}
def trial(name):
    p=source.HERE;info=source.campaign.read(p/'SOURCE.json')
    cfg=dict(seed=str(info['job']['seed']),stats=info['stats'],keys=list(map(bool,info['stats'][12:15])),deck=info['deck'],
             held=info['held'],belt=info['belt'],event_misc=info['event']['words']['misc'],reward_rng=info['last']['words'],choices=PLANS[name])
    dest=p/f'RETAIL_{name}.json'
    if dest.exists():
        saved=source.campaign.read(dest)
        assert saved['source_capture']==source.campaign.sha(p/'SOURCE.json') and saved['peer']==source.campaign.sha(p/'peer.py')
        assert saved['fixture_sources']['MaskedReward.java']==source.campaign.sha(p/'MaskedReward.java')
        return
    def prepare(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.maskreward='+str(folder)]
    doc=run(info['job']['seed'],'registered-mask-'+name,[p/'MaskedReward.java'],p/'peer.py',prepare)
    doc.update(plan=PLANS[name],physical_start=info['packet'],peer=source.campaign.sha(p/'peer.py'),
               source_capture=source.campaign.sha(p/'SOURCE.json'))
    source.campaign.write(dest,doc);print(name,doc['rows'][0]['options'],doc['rows'][-1]['screen'],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or PLANS:trial(name)
