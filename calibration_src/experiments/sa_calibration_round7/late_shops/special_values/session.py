import json
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import session as base

PROOF=json.loads(Path(__file__).with_name('ORIGINAL.json').read_text())
PAID=base.PAYMENT|frozenset(PROOF['ordinary_payment'])
COUNTERS={int(k):v for k,v in PROOF['counters'].items()}
HEALTH={int(k):v for k,v in PROOF['health'].items()}
FACES=base.PASSIVE|set(COUNTERS)|set(HEALTH)
OP='r7_verified_store_counter_or_health'

def settled(before,after,slot):
    row=base.row_at(before,slot);face=int(row[1]);price=int(row[3])
    held=base.stock.relics(before)
    if not (row[0]==2 and face in FACES and face not in dict(held) and len(held)<40 and set(dict(held))<=PAID and 0<price<=before[2]):
        return False
    delta=HEALTH.get(face,0)
    if delta and set(dict(held)) & base.stock.HEAL_MODS:return False
    shelf=base.stock.stock(before)
    return (after[:3]==(before[0]+delta,before[1]+delta,before[2]-price) and after[3:23]==before[3:23]
         and base.stock.relics(after)==held+((face,COUNTERS.get(face,0)),) and base.stock.deck(after)==base.stock.deck(before)
         and base.stock.stock(after)==shelf[:slot]+((0,)*5,)+shelf[slot+1:])

install=bind(base.install,PASSIVE=FACES,settlement=settled,OP=OP)
