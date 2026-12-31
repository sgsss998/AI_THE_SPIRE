"""Reuse the measured rare-boss settlement for a passive inventory at a completed Act II Collector fight."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....development_rewards.encounters import session as room
from ....deep_state.historical_routes.current.fish import session as fish

ITEMS={room.game.relic_id(name) for name in ('PANDORAS_BOX','OMAMORI','TINY_CHEST','PEN_NIB','MUMMIFIED_HAND','THE_COURIER')}
def eligible(v):
    held=set(dict(room.game.relics(v)))
    return (v[4:10]==(2,20,2,0,7,0) and not any(v[17:22]) and len(held)==int(v[23])
            and room.game.relic_id('PANDORAS_BOX') in held and held<=ITEMS)

class Wallet(room.Room):
    __init__=bind(room.Room.__init__,held=eligible)

class Boss(room.Boss):
    __init__=bind(room.Boss.__init__,Room=Wallet)
def collector(env,step):
    rows=room.enemy_receipt(env,step)
    return bool(rows and [m['id'] for m in rows].count('THE_COLLECTOR')==1 and all(m['id'] in ('THE_COLLECTOR','TORCH_HEAD') for m in rows))
def install(engine):
    from types import SimpleNamespace
    checks=SimpleNamespace(game=room.game,enemy_receipt=collector)
    attach=bind(fish.install,allowed=eligible,room=checks,Boss=Boss)
    if not getattr(engine,'_registered_collector_purse',False):
        attach(engine);engine._registered_collector_purse=True
    return engine
project=bind(room.menus.project,SOURCES=room.menus.SOURCES+(Boss,))
