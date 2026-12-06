from pathlib import Path
from experiments.sa_calibration_round6.reference import write
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ...deep_state.gremlin_leader.original import execute
HERE=Path(__file__).parent
def run():
    eggs=('relics.MoltenEgg2','relics.ToxicEgg2','relics.FrozenEgg2')
    defs=dump(('shop.ShopScreen',*eggs))
    init=defs['shop.ShopScreen']['initCards()V']
    assert sum('onPreviewObtainCard' in l for l in init)==2
    rows=[l.split('\t') for l in execute(HERE/'RetailEggShelf.java','RetailEggShelf',eggs).splitlines() if l.startswith('CHECK\t')]
    assert len(rows)==18
    code={k:v for k,v in defs['shop.ShopScreen'].items() if k.startswith(('initCards(','purchaseCard(','purgeCard('))}
    write(HERE/'ORIGINAL.json',dict(original=RETAIL,methods=code,checks=rows,scope='Original egg preview and permanent acquisition hooks, using a test face with an upgrade counter. Both card lists are processed by original ShopScreen.initCards.'))
if __name__=='__main__':run()
