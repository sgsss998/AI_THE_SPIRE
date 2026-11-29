"""Inspect what the current engine actually does when the hidden physical item is chosen."""
from . import capture
from ..following_combat.capture import replay
from ... import campaign,returned_shop_and_jaw_thorns as edition
from ...event_results import session as data
from ...shop_range.followup import effects
def one(index):
    row=campaign.read(capture.HERE/'cases'/f'{index}.json')
    e,s,f=replay(edition,row['job'],row['actions'])
    env=e._source._env
    orig=env.observe()
    for item in row['underlying']:
        if item['kind']!='RELIC':continue
        clone=env.clone()
        if not clone.step(81+item['slot']):raise ValueError(index)
        now=clone.observe()
        print(index,item['attributes'][0],[(int(k),int(v)) for k,v in data.relics(now) if k not in dict(data.relics(orig))],
              list(now[:6]),list(orig[:6]),effects.reader().streams(clone)[1]==effects.reader().streams(env)[1],flush=True)
if __name__=='__main__':
    import sys
    for idx in sys.argv[1:]:one(int(idx))
