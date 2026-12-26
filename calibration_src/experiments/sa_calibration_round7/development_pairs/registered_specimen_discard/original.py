import json
from . import source
from ..registered_boss_threshold import original as split
from ..event_deck_selection import live
PLANS={'first':('play','invalidcancel','invalidconfirm','pick 4','confirm'),
       'defend':('play','pick 8','confirm'),
       'sneaky':('play','pick 18','confirm'),
       'second_strike':('play','pick 5','confirm'),
       'undo_replace':('play','pick 4','undo','pick 8','replace 5','replace 18','confirm')}
def run(label):
    p=source.HERE;cfg=source.position()
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display,ops=PLANS[label])))
        return ['-Dr7.split.threshold='+str(root),'-Dspire.r7.picker='+str(root)]
    inputs=[split.HERE/'ThresholdPosition.java',p/'DiscardPosition.java',p.parent/'act_four_edits/rebirth/PickerClick.java']
    r=live.run(cfg['seed'],'specimen-disc-'+label,inputs,p/'peer.py',prepare)
    r.pop('last',None);r.update(position=cfg,plan=PLANS[label],peer=source.campaign.sha(p/'peer.py'))
    source.campaign.write(p/f'RETAIL_{label}.json',r)
    print(label,len(r['rows']),r['errors'],flush=True)
if __name__=='__main__':
    import sys
    for label in sys.argv[1:] or PLANS:run(label)
