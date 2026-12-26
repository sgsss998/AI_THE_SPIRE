from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from experiments.sa_calibration_round6.reference import write
from ...deep_state.gremlin_leader.original import execute
HERE=Path(__file__).parent
def run():
    facts=dump(('shop.ShopScreen','relics.MawBank','cards.CardGroup','relics.CeramicFish'))
    b=facts['shop.ShopScreen']
    open_code=next(v for k,v in b.items() if k.startswith('purchasePurge('));confirm=b['purgeCard()V']
    assert not any('loseGold' in l for l in open_code) and any('loseGold' in l for l in confirm)
    assert any('getGroupWithoutBottledCards' in l for l in open_code)
    lines=execute(HERE/'RetailBank.java','RetailBank',('relics.MawBank','rooms.ShopRoom','rooms.EmptyRoom','audio.SoundMaster'))
    checked=[l for l in lines.splitlines() if l.startswith('CHECK\t')];assert len(checked)==8
    write(HERE/'ORIGINAL.json',dict(jar=RETAIL,bank_checks=checked,paid_only_on_confirmation=confirm,open_no_payment=open_code))
if __name__=='__main__':run()
