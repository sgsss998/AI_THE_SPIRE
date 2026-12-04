from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...deep_state.bronze_boss.session import opening
from ...death_family import session as fight
from ...death_family.thief_rewards.observation.build import build
from ...event_results import session as game
from ..discovery_after_casualty.session import offer_actions
from ..retail_combat.retained_split import decision_pages

HERE=Path(__file__).resolve().parent
TOY=game.relic_id('TOY_ORNITHOPTER')
@lru_cache(maxsize=1)
def kernel():
    with TemporaryDirectory() as folder:return build(folder,HERE/'healing.cpp','_r7_discovery_heal_five')

def eligible(frame,engine,witness):
    if witness['input']!=2 or not witness['undecided'] or witness['over'] or any(witness[k] for k in ('card_queue','end_queued','turn_ended')):return None
    if not witness['queue'] and opening(frame,engine):
        return ()
    if witness['queue']!=1 or TOY not in dict(game.relics(frame.state.vector)):return None
    dead=fight.casualties(frame,witness)
    if not dead or dead[1] or [r['id'] for r in witness['rows']]!=['ACID_SLIME_S','SPIKE_SLIME_M'] or dead[0]!=[0]:return None
    corpse=witness['rows'][0]
    if not set(corpse['powers'])<={'WEAK'} or corpse['block'] or not kernel().pending(engine._source._env):return None
    return (0,)


def attach(owner):
    pages=decision_pages(owner);prior=pages._publish;engine=pages._backing
    def publish(frame):
        before=pages._source;out=prior(frame)
        if (before is None or before.done or frame.done or frame.page!='DELEGATED' or frame.action_gaps or frame.policy_mask!=frame.supported_actions or
                out.action_gaps!=('death_boundary_unknown',) or any(out.supported_actions) or frame.state.vector[3:10]!=before.state.vector[3:10]):return out
        raw=engine._raw;env=engine._source._env
        if raw is not engine._source._current or frame.engine_steps!=raw.engine_steps or frame.engine_steps!=env.steps or frame.state.vector[993:1253]!=raw.raw_base[993:1253]:return out
        if not offer_actions(raw,frame,env):return out
        dead=eligible(frame,engine,fight.r3.ordinary.observer().inspect(env))
        if dead is None:return out
        vector=list(out.state.vector)
        for i in dead:
            start=993+52*i
            vector[start+10:start+52]=[0]*42
        pages.phase=fight.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(vector)),supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
