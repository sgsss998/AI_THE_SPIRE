import json,sys
from .. import source
from .position import HERE
from ...event_deck_selection import live
def run(target):
    cfg=source.campaign.read(HERE/'INPUT.json')
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display,target=target)))
        return ['-Dr7.split.threshold='+str(root)]
    src=[source.parent.HERE/'ThresholdPosition.java',HERE/'DescendantPosition.java']
    r=live.run(cfg['seed'],f'specimen-second-split-{target}',src,HERE/'peer.py',prepare)
    r.pop('last',None);r.update(physical_target=target,input=source.campaign.sha(HERE/'INPUT.json'),peer=source.campaign.sha(HERE/'peer.py'))
    source.campaign.write(HERE/f'RETAIL_{target}.json',r)
    print(target,[[a['current_hp'] for a in row['actors']] for row in r['rows']],r['rows'][1]['objects']['specimen_death'],flush=True)
if __name__=='__main__':
    for target in map(int,sys.argv[1:] or (0,2,4)):run(target)
