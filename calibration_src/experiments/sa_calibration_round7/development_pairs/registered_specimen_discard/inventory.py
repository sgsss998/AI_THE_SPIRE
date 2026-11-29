"""Independently read exhaust, master deck and pending Nightmare cards at the registered attack."""
from ..fixed_hand_bottles.session import reader
from ...event_results.session import deck,relics
from . import source
def run():
    case,job=source.data();e,s,f=source.replay(source.previous,job,case['prefix'][:-1])
    names=e._source._backend.CARD_IDS
    seq=lambda obj:[[names[c[0]-1],*c[1:]] for c in obj]
    raw=source.parent.old.snap(e,f)
    data=dict(seed=job['seed'],original_case=source.campaign.sha(source.parent.HERE/'UNRESOLVED_1034.json'),
      packet=raw['packet'],exhaust=seq(reader().exhaust(e._source._env)),nightmares=seq(raw['piles'][3]),nightmare_counts=raw['piles'][4],
      master_deck=[[names[k-1],up] for k,up in deck(f.state.vector)])
    assert raw['packet']==case['before']['packet']
    source.campaign.write(source.HERE/'INVENTORY.json',data)
    print(data['exhaust'],flush=True)
if __name__=='__main__':run()
