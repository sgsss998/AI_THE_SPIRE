from pathlib import Path
import json
from ..angry_deaths.baseline import campaign
from ..event_deck_selection import live
HERE=Path(__file__).parent
def run():
    config=campaign.read(HERE/'INPUT.json')
    def prepare(root,display):
        (root/'cards').write_text(json.dumps(config));(root/'seed').write_text(display)
        return ['-Dspire.r7.discard='+str(root)]
    proof=live.run(config['seed'],'angry-discard',[HERE/'LiveDiscard.java'],HERE.parent/'angry_deaths/peer.py',prepare)
    assert len(proof['rows'])==42 and all(set(r['discard'])=={r['first'],r['second']} and sorted(r['hand']+r['discard'])==list(range(7)) for r in proof['rows'])
    proof.update(hand=config['cards'],scope='Controlled live seven-card two-discard window. 42 ordered pairs selected, both undo operations, third selection blocked, exact two cards discarded.')
    campaign.write(HERE/'LIVE_DISCARD.json',proof);print(len(proof['rows']),flush=True)
if __name__=='__main__':run()
