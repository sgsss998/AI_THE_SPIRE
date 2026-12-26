"""Extract the last actual hand and new underlying menu for the independent follow-up owner."""
from collections.abc import Mapping
from . import positions,edition
from ..following_combat.capture import replay,step
from ...ordinary_pairs.horn import cards
from ... import campaign

def plain(x):
    if isinstance(x,Mapping):return {k:plain(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [plain(v) for v in x]
    return x

def run():
    target=positions.HERE/'followup';all_rows=[]
    for i in (6585,6545,4210,3245):
        source=campaign.read(target/f'{i}.json');actions=source['full_prefix'];job=source['job']
        e,s,f=replay(edition,job,actions[:-1]);names=e._source._backend.CARD_IDS
        hand=cards(e)[0] if e._raw.raw_base[7] else ();rows=[]
        for slot,c in enumerate(hand):
            # The physical reader reports card id plus one, instance id and upgrade separately.
            rows.append(dict(slot=slot,raw_card=c,id=names[c[0]-1]))
        before=dict(page=f.page,hand=rows,action=actions[-1])
        f=step(s,f,actions[-1]);opts=e._raw.choice_metadata
        groups=[{k:it[k] for k in ('slot','sim_action','kind_name','source_ref','card_identity','legal') if k in it}
                 for it in opts.get('choices',[])]
        all_rows.append(dict(index=i,before=before,physical_after_choice_rows=plain(groups)))
    campaign.write(target/'DETAILS.json',all_rows)
if __name__=='__main__':run()
