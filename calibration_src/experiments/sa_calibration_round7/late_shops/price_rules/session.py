"""Bind retail purchase discount, remaining price tags and the purge service to the same sale."""
import json
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import session as base
from ..special_values import session as values
PERMISSIONS=json.loads(Path(__file__).with_name('ORIGINAL.json').read_text())
PAID={row['wire'] for row in PERMISSIONS['items'].values() if row['ordinary']}
MEMBER=base.stock.relic_id('MEMBERSHIP_CARD')
MASK=base.stock.relic_id('SMILING_MASK')
OP='r7_complete_price_list'

def half(cost):return (int(cost)+1)//2
def settled(v,w,slot):
    row=base.row_at(v,slot);prior=base.stock.relics(v);held=set(dict(prior))
    if not (row[0]==2 and row[1]==MEMBER and MEMBER not in held and held<=PAID and len(prior)<40 and 0<row[3]<=v[2]):return False
    prices=list(base.stock.stock(v))
    for i,item in enumerate(prices):
        if i==slot:prices[i]=(0,)*5
        elif item[0]!=0 and i<14:
            charge=50 if i==13 and MASK in held else half(item[3])
            prices[i]=item[:3]+(charge,)+item[4:]
    return (w[:3]==(v[0],v[1],v[2]-row[3]) and w[3:23]==v[3:23] and base.stock.relics(w)==prior+((MEMBER,0),)
        and base.stock.stock(w)==tuple(prices) and base.stock.deck(w)==base.stock.deck(v))

install_member=bind(base.install,PASSIVE={MEMBER},settlement=settled,OP=OP)
all_ordinary=bind(values.settled,PAID=PAID)
install_extra=bind(base.install,PASSIVE=values.FACES,settlement=all_ordinary,OP='r7_original_payment_permissions')
def install(engine):return install_member(install_extra(engine))
