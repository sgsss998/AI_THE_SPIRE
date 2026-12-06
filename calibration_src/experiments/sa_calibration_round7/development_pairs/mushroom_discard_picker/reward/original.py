import json,sys
from . import source
from ...mushroom_statue_loot import original as inherited
from ...event_deck_selection.live import run
PLANS={
    'purse_first':['gold','mushroom','potion','try0','card','take0','leave'],
    'take_second':['card','back','potion','card','try0','take1','drop0','mushroom','gold','leave'],
    'take_third':['mushroom','potion','card','take2','gold','leave'],
    'pass':['leave']}
HERE=source.HERE
def trial(label):
    snap=source.campaign.read(HERE/'SOURCE.json');case=source.campaign.read(source.CASE)
    cfg=dict(seed=str(case['job']['seed']),stats=case['stats'],keys=list(map(bool,case['stats'][12:15])),deck=snap['deck'],
        event_misc=snap['before'][0]['words']['misc'],reward_rng=snap['before'][-1]['words'],choices=PLANS[label])
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.mushrooms='+str(root)]
    peer=inherited.HERE/'peer.py'
    d=run(case['job']['seed'],'mushroom-memory-reward-'+label,[HERE/'MushroomFight.java'],peer,prepare)
    d.update(plan=PLANS[label],case=source.campaign.sha(source.CASE),physical_start=case['packet'],peer=source.campaign.sha(peer),source_capture=source.campaign.sha(HERE/'SOURCE.json'))
    source.campaign.write(HERE/f'RETAIL_{label}.json',d);print(label,d['rows'][0]['options'],d['rows'][0]['relics'],d['rows'][-1]['screen'],flush=True)
if __name__=='__main__':
    for label in sys.argv[1:] or PLANS:trial(label)
