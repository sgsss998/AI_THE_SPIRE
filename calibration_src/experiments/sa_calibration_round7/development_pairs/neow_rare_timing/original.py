"""Observe the same physical rare-card gift at native frame resolution and compare the final UUID."""
from pathlib import Path
import json
from ... import campaign
from ..discovery_mechanics import live
HERE=Path(__file__).resolve().parent
def run(seed):
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(display=display)))
        return ['-Dspire.r7.giftFrames='+str(root/'frames')]
    out=live.run(seed,'rare-gift-'+str(seed),[HERE/'GiftFrames.java'],HERE/'peer.py',prepare)
    first,offer,leave,mapped=out['rows']
    assert len(leave['deck'])==len(first['deck'])+1 and leave['deck']==mapped['deck'] and leave['deck'][:-1]==offer['deck']
    card=leave['deck'][-1];old=first['deck']
    assert all(leave[k]==first[k] for k in ('belt','hp','gold','max_hp'))
    pending=[f for f in out['frames'] if f['deck']==old and f['pending']==[card]]
    settled=[f for f in out['frames'] if f['deck']==leave['deck'] and not f['pending']]
    assert pending and settled and pending[0]['frame']<settled[-1]['frame'],[(len(f['deck']),f['pending']) for f in out['frames']]
    out.update(early_frame=pending[0]['frame'],settled_frame=settled[-1]['frame'],settled_card=card[:2],only_leave=leave['options']==['leave'])
    campaign.write(HERE/f'RETAIL_{seed}.json',out)
    print(seed,card[:2],out['early_frame'],out['settled_frame'],flush=True)
if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:run(int(arg))
