from .baseline import HERE,campaign
from ..event_deck_selection import live as retail
import json

def run():
    rows=campaign.read(HERE/'ORIGINAL.json')['rows']
    def prepare(root,key):
        (root/'trials').write_text(json.dumps(rows));(root/'seed').write_text(key)
        return ['-Dspire.r7.anger='+str(root)]
    d=retail.run(rows[0]['seed'],'anger-damage',[HERE/'LiveAnger.java'],HERE/'peer.py',prepare)
    assert len(d['rows'])==29 and all(a['index']==b['index'] and a['expected']==b['strength'] and b['is_dying'] for a,b in zip(rows,d['rows']))
    d['scope']='A controlled isolated live retail process replays the positive HP losses from each of the 29 preceding physical traces, applying the original monster damage, die and power actions. These are targeted callbacks, not entire original seed replays.'
    campaign.write(HERE/'LIVE_ORIGINAL.json',d);print(len(d['rows']),'live retail deaths',flush=True)
if __name__=='__main__':run()
