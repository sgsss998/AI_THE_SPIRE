"""Generate the first later cross-class reward from the same original rarity and card RNG state."""
import json
from . import source
from ..event_deck_selection import live

def run():
    job,_=source.inputs();seed=job['seed'];expected=source.campaign.read(source.HERE/'NEXT_FIGHT.json')['first_reward']
    allow=('stats','held','room','card_start','bias_start')
    def prepare(root,display):
        c=dict(seed=str(seed),display=display,**{k:expected[k] for k in allow})
        (root/'source').write_text(json.dumps(c))
        return ['-Dspire.r7.shardcards='+str(root)]
    data=live.run(seed,'floor-ten-shard-first-cross-color',[source.HERE/'ShardCards.java'],source.HERE/'card_peer.py',prepare)
    expected_fields={k:expected[k] for k in ('cards','card_end','bias_end')}
    actual=dict(cards=[r[:2] for r in data['cards']],card_end=data['card_end'],bias_end=data['bias_end'])
    diff={k:dict(sim=expected_fields[k],original=actual[k]) for k in actual if actual[k]!=expected_fields[k]}
    source.campaign.write(source.HERE/'NEXT_RETAIL.json',dict(original=data,simulated=expected_fields,differences=diff,
        position=source.campaign.sha(source.HERE/'NEXT_FIGHT.json')))
    print(actual,diff,flush=True)
if __name__=='__main__':run()
