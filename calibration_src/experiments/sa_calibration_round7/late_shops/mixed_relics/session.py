"""Original purchase hooks for plain merchant stocks with independently allowed payer inventory."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import session as store
from ..price_rules.session import PAID

K=store.stock.relic_id
BOOTS,FLOWER,WAFFLE=(K(s) for s in ('WING_BOOTS','HAPPY_FLOWER','LEES_WAFFLE'))
VALUES={BOOTS:4,FLOWER:1,WAFFLE:0}

def settled(v,w,slot):
    row=store.row_at(v,slot);item=row[1];held=store.stock.relics(v);rack=store.stock.stock(v)
    if (row[0]!=2 or item not in VALUES or item in dict(held) or not set(dict(held))<=PAID or
        len(held)>=40 or not 0<row[3]<=v[2]):return False
    hp,cap=v[:2]
    if item==WAFFLE:
        if set(dict(held))&store.stock.HEAL_MODS:return False
        hp=cap=cap+7
    return (w[:3]==(hp,cap,v[2]-row[3]) and w[3:23]==v[3:23] and store.stock.deck(w)==store.stock.deck(v) and
            store.stock.relics(w)==held+((item,VALUES[item]),) and store.stock.stock(w)==rack[:slot]+((0,)*5,)+rack[slot+1:])

install=bind(store.install,PASSIVE=set(VALUES),settlement=settled,OP='r7_original_merchant_boots_flower_waffle')
