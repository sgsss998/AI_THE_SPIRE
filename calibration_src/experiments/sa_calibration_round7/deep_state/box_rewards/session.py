"""Settle ordinary rewards after an equipped Pandora's Box has finished transforming the deck."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from silent_env.observation import schema
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...later_combat_rewards import session as base
BOX=base.game.relic_id('PANDORAS_BOX')
eligible=_local_dependencies(base.eligible,KNOWN=base.KNOWN|{BOX})
ended=_local_dependencies(base.combat.ended,inventory=eligible)
PARASITE=schema()['enums']['CardId']['PARASITE']+1
MASS=schema()['enums']['MonsterId']['WRITHING_MASS']+1
SPECIAL={base.game.relic_id(k) for k in ('OMAMORI','DARKSTONE_PERIAPT','CERAMIC_FISH')}

@lru_cache(maxsize=1)
def implant():
    with TemporaryDirectory() as w:return build(w,Path(__file__).with_name('implant.cpp'),'_r7_mass_implant')

def eligible_end(before,source,env):
    if ended(before,source):return True
    if before is None or before.done or source.done or before.engine_steps+1!=source.engine_steps:return False
    a,b=before.state.vector,source.state.vector
    held=dict(base.game.relics(b))
    return (a[3:6]==b[3:6] and a[4:10]==(3,20,9,1,5,0) and b[6:10]==(2,0,5,0)
            and 0<b[0]<=b[1]==a[1] and a[993]==MASS and not any(a[1045:1253])
            and base.game.deck(b)==base.game.deck(a)+((PARASITE,0),) and b[22]==a[22]+1
            and list(held)==[k for k,_ in base.game.relics(a)] and not SPECIAL.intersection(held)
            and eligible(b) and implant().read(env,source.engine_steps,int(b[3])))

class BoxLoot(base.Later):
    __init__=_local_dependencies(base.old.Ordinary.__init__,eligible=eligible)

def install(engine):
    owner=engine._inner.delegate
    previous=owner._capture
    def capture(source):
        before=owner._prior;frame=previous(source)
        if (frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or not eligible_end(before,source,owner._provider.backend._env)
                or BOX not in dict(base.game.relics(source.state.vector))):return frame
        core=owner._provider.backend._env
        w=base.money.combat.r3.ordinary.observer().inspect(core)
        if (w['steps']!=source.engine_steps or w['in_battle'] or w['alive'] or w['queue'] or w['card_queue'] or not w['rows']
                or any(m['id'] not in base.money.combat.MONSTERS or m['id'] in {'LOOTER','MUGGER'} or m['targetable']
                       or m['half_dead'] or m['escaping'] or m['hp'] for m in w['rows'])):return frame
        try:
            loot=BoxLoot(owner._provider,owner._delegate,False)
            base.check_all(owner._provider,loot.rows,False)
        except Unsupported:return frame
        owner._reward=loot
        return previous(source)
    owner._capture=capture
    return engine

project=_local_dependencies(base.menus.project,SOURCES=base.menus.SOURCES+(BoxLoot,))
