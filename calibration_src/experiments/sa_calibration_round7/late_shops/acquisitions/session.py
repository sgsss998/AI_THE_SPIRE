import json
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...event_results.session import TYPES
from .. import session as base
from ..egg_shelves.session import EGGS,face
from ..price_rules.session import PAID
K=base.stock.relic_id
ORIG=json.loads(Path(__file__).with_name('ORIGINAL.json').read_text())
DOLL=K('DU_VU_DOLL')
COUNTERS={K('TINY_CHEST'):1,K('MATRYOSHKA'):3,K('GIRYA'):1}
ALL=set(ORIG['ordinary'].values())|set(EGGS)|set(COUNTERS)|{DOLL}

def settled(v,w,slot):
    row=base.row_at(v,slot);id_=int(row[1]);old=base.stock.relics(v);held=set(dict(old))
    if not (row[0]==2 and id_ in ALL and id_ not in held and held<=PAID and len(held)<40 and 0<row[3]<=v[2]):return False
    cards=base.stock.deck(v);shelf=list(base.stock.stock(v));counter=COUNTERS.get(id_,0)
    if id_==DOLL:counter=1+sum(TYPES[str(c-1)]=='CURSE' for c,up in cards)
    shelf[slot]=(0,)*5
    if id_ in EGGS:
        for i,item in enumerate(shelf):
            if item[0]==1:shelf[i]=(1,*face(item,{EGGS[id_]}),*item[3:])
    return (w[:3]==(v[0],v[1],v[2]-row[3]) and w[3:23]==v[3:23] and base.stock.relics(w)==old+((id_,counter),)
        and base.stock.stock(w)==tuple(shelf) and base.stock.deck(w)==cards)
install=bind(base.install,PASSIVE=ALL,settlement=settled,OP='r7_checked_equip_counter')
