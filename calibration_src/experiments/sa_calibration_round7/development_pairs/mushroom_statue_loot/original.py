"""Regenerate the event's own rewards in the retail engine from the archived RNG cursors."""
import json
import sys
from .source import CASE,HERE,campaign
from ..event_deck_selection import live

PLANS={
    'gold_mushroom': ['try0','gold','mushroom','potion','card','take0','leave'],
    'discard_first': ['drop0','potion','mushroom','card','take1','gold','leave'],
    'open_first': ['card','try0','back','potion','try1','card','take2','drop0','gold','mushroom','leave'],
    'leave': ['leave'],
}
def run(label):
    case=campaign.read(CASE);source=campaign.read(HERE/'SOURCE.json');rows=source['before']
    cfg=dict(seed=str(case['job']['seed']),stats=case['stats'],keys=list(map(bool,case['stats'][12:15])),deck=case['deck'],event_misc=rows[0]['streams']['misc'],
            reward_rng=rows[-1]['streams'],choices=PLANS[label])
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.mushrooms='+str(root)]
    out=live.run(case['job']['seed'],'statue-mushrooms-'+label,[HERE/'MushroomFight.java'],HERE/'peer.py',prepare)
    out.update(plan=PLANS[label],case=campaign.sha(CASE),physical_start=case['packet'],peer=campaign.sha(HERE/'peer.py'),
               source_capture=campaign.sha(HERE/'SOURCE.json'))
    campaign.write(HERE/('ORIGINAL_'+label+'.json'),out)
    print(label,out['rows'][0]['options'],out['rows'][-1]['screen'],out['generated'],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or PLANS:run(name)
