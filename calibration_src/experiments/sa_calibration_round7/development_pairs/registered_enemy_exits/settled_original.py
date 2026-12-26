"""Capture the same original combat commands after all newly dead enemies finish fading."""
from . import original,source
from ..event_deck_selection import live
import json,sys
def run(i,control=False):
    h=source.HERE;case=str(i)+('_threshold' if control else '')
    fast=source.campaign.read(h/f'RETAIL_{case}.json');cfg=fast['inputs']
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        (root/'await_fade').touch()
        return ['-Dr7.curl='+str(root)]
    r=live.run(cfg['seed'],f'registered-fade-{case}',[h/'CurlRoom.java']+([h/'PriorCasualty.java'] if any(not m['hp'] for m in cfg['actors']) else []),(h/'prior_peer.py' if any(not m['hp'] for m in cfg['actors']) else h/'fade_peer.py'),prepare)
    r.pop('last',None);r.update(source_fast=source.campaign.sha(h/f'RETAIL_{case}.json'),peer=source.campaign.sha((h/'prior_peer.py' if any(not m['hp'] for m in cfg['actors']) else h/'fade_peer.py')))
    source.campaign.write(h/f'FADED_{case}.json',r)
    print(case,[[(m['hp'],m['block'], m['powers']) for m in s['actors']] for s in r['rows']],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else original.FOLLOW:run(i)
    if not sys.argv[1:]:run(1114,True)
