"""Recover the exact pre-visit stock and the complete original policy trace of the old shop."""
import gzip
import json
from pathlib import Path
from experiments.public_shop.session import shop_rows,row_at
from ...shop_range.audit import REL,POT
from ...event_results.session import deck,relics
from ... import campaign
from ..chest_forge_mushroom import edition as parent
from ..joint_reward_stops import source as registered
from ..following_combat.capture import replay,step,legal
from ..elite_modifiers.paired_orders import POTIONS

HERE=Path(__file__).resolve().parent
ARCHIVE=HERE.parent/'chest_forge_mushroom/natural-493.json.gz'
def inputs():
    case=campaign.read(registered.HERE/'CASE_493.json')
    return case['job'],json.load(gzip.open(ARCHIVE))
def at(runtime,n=144):
    job,r=inputs();return replay(runtime,job,r['actions'][:n])
def observe(e,f):
    v=e._raw.raw_base;visible=f.state.vector;ids=e._source._backend.CARD_IDS;opts=legal(f)
    listing=[]
    if f.page in ('SHOP_ROOM','SHOP_SCREEN'):
        for i,(j,x) in enumerate(shop_rows(v)):
            kind,item,up,price,extra,legal_row=map(int,x)
            name=ids[item-1] if kind==1 else REL[item] if kind==2 else POT[item] if kind==3 else 'PURGE'
            listing.append(dict(slot=j,public=110+i,kind=kind,item=item,up=up,price=price,extra=extra,enabled=bool(legal_row),visible=110+i in opts,name=name))
    return dict(page=f.page,gaps=f.action_gaps,mask=opts,engine_steps=f.engine_steps,stats=v[:16],
                held=[(REL[k],int(n)) for k,n in relics(v)],belt=[POTIONS.get(int(w)) for w in v[17:17+int(v[16])]],
                deck=[(ids[k-1],u) for k,u in deck(v)],offers=listing,packet=e._raw.packet_sha256)
def run():
    job,r=inputs();e,s,f=at(parent,142);rows=[]
    for t in range(142,159):
        obs=observe(e,f);a=r['actions'][t];rows.append(dict(step=t,next=a,**obs))
        print(t,obs['page'],obs['gaps'],obs['held'],obs['belt'],[(o['public'],o['slot'],o['name'],o['price'],o['enabled']) for o in obs['offers'] if (o['enabled'] and not o['visible']) or t==144],flush=True)
        f=step(s,f,a)
    campaign.write(HERE/'SOURCE.json',dict(parent=parent.interface_signature().state_sha256,job=job,archive=campaign.sha(ARCHIVE),rows=rows))
if __name__=='__main__':run()
