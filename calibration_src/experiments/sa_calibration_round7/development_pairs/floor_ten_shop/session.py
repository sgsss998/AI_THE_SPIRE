"""Validate the quoted shard and consumption of the Silent's active or spent Maw Bank."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...late_shops import session as shop
from ...late_shops.payment import session as pay
from ...late_shops.prism import session as prism

CARRIED={shop.stock.relic_id(name) for name in ('RING_OF_THE_SNAKE','DREAM_CATCHER','MATRYOSHKA','TINY_CHEST','MAW_BANK')}
ordinary=bind(prism.settlement,PAID=CARRIED)
OP='r7_shop_spend_on_prism_with_maw_bank'

def install(engine):
    if getattr(engine,'_r7_shard_and_bank',False):return engine
    raw=engine._source
    def settled(v,w,slot):
        if set(dict(shop.stock.relics(v)))!=CARRIED or not ordinary(v,w,slot):return False
        env=raw._env
        # The same callback validates the preview before publishing and the actual purchase afterward.
        live=tuple(env.observe())
        if shop.stock.relics(live)==shop.stock.relics(v):
            if live[:112]!=v[:112] or shop.stock.stock(live)!=shop.stock.stock(v):return False
            trial=env.clone()
            if not trial.is_valid(81+slot) or not trial.step(81+slot):return False
            live=tuple(trial.observe());env=trial
        return live[:112]==w[:112] and shop.stock.deck(live)==shop.stock.deck(w) and shop.stock.stock(live)==shop.stock.stock(w) and not pay.bank(env)
    bind(shop.install,PASSIVE={prism.PRISM},settlement=settled,OP=OP)(engine)
    engine._r7_shard_and_bank=True
    return engine
