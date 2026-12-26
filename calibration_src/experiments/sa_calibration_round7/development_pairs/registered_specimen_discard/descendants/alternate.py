"""Use independently chosen starting AI states to exercise both next intents of the vanished parent."""
import json
from ....shop_range.followup.effects import Sequence
from . import original
def run():
    h=original.HERE;cfg=original.source.campaign.read(h/'INPUT.json')
    calls,a,b=cfg['rng']['ai'];stream=Sequence((a,b,calls))
    for shift in range(100):
        probe=Sequence(stream.state())
        upcoming=[probe.integer(100) for _ in range(3)]
        if upcoming[2]<30:break
        stream.integer(100)
    else:raise AssertionError('No second intent')
    a,b,cnt=stream.state()
    cfg['rng']['ai']=[cnt,a,b]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display,target=0)))
        return ['-Dr7.split.threshold='+str(root)]
    java=[original.source.parent.HERE/'ThresholdPosition.java',h/'DescendantPosition.java']
    r=original.live.run(cfg['seed'],'specimen-other-parent-intent',java,h/'peer.py',prepare)
    r.pop('last',None);r.update(shift=shift,ai_start=cfg['rng']['ai'],predicted_rolls=upcoming,starting_layout=original.source.campaign.sha(h/'INPUT.json'),peer=original.source.campaign.sha(h/'peer.py'))
    original.source.campaign.write(h/'ALT_PARENT_MOVE.json',r)
    print(shift,upcoming,r['rows'][1]['actors'][1],flush=True)
if __name__=='__main__':run()
