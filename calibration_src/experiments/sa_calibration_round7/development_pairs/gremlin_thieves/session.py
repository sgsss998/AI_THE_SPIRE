"""Expose actual physical inputs after a verified corpse blast or an Angry gremlin dies."""

from dataclasses import dataclass,replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.interface import InterfaceMismatch
from ...death_family import session as battle
from ...ordinary_pairs import horn,horn_shuffle
from . import rules

EXTRA={'CORPSE_EXPLOSION','ANGRY'}
separate=bind(battle.casualties,RESIDUAL=battle.RESIDUAL|EXTRA)
ENEMIES={battle.MONSTERS[n]+1 for n in rules.GREMLINS|rules.THIEVES}

@dataclass
class Position:
    frame:object
    actors:tuple
    cards:tuple
    shuffle:tuple

def attach(owner):
    layer=owner
    while not isinstance(layer,battle.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','owner','base') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing ordinary combat layer')
    pages=layer.pages
    if pages._source is not None or getattr(pages,'_gremlin_thief_proof',False):raise InterfaceMismatch('Install once before reset')
    previous=pages._publish
    recent=None;seen_key=None;proved=set()
    def publish(frame):
        nonlocal recent,seen_key,proved
        before=pages._source;old=recent;recent=None
        out=previous(frame)
        v=frame.state.vector
        if frame.done or frame.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in ENEMIES:
            seen_key=None;proved=set();return out
        engine=pages._backing;raw=engine._raw;env=engine._source._env
        if (raw is not engine._source._current or raw.engine_steps!=frame.engine_steps or
                v[993:1253]!=raw.raw_base[993:1253]):return out
        trace=battle.r3.ordinary.observer().inspect(env);actors=tuple(trace['rows'])
        if not actors or not (set(m['id'] for m in actors)<=rules.GREMLINS or set(m['id'] for m in actors)==rules.THIEVES):
            seen_key=None;proved=set();return out
        key=(tuple(v[3:10]),tuple((m['id'],m['max']) for m in actors))
        if key!=seen_key:seen_key=key;proved=set()
        # A physical shuffle is needed only when a poisoned Mad Gremlin can die this turn.
        need_shuffle=any(m['id']=='MAD_GREMLIN' and m['powers'].get('POISON') for m in actors)
        p=Position(frame,actors,horn.cards(engine),horn_shuffle.stream(env) if need_shuffle else ())
        recent=p
        split=separate(frame,trace)
        if not split or split[1]:return out
        dead=set(split[0])
        unusual={i for i in dead if EXTRA.intersection(actors[i]['powers'])}
        unknown=unusual-proved;corrections={}
        if unknown:
            a=getattr(pages,'_last_action',None)
            if (old is None or old.frame is not before or type(a) is not int or not before.supported_actions[a] or
                    before.engine_steps+1!=frame.engine_steps or old.frame.state.vector[3:10]!=v[3:10] or
                    tuple((m['id'],m['max']) for m in old.actors)!=key[1] or
                    any(old.actors[i]['hp']<=0 for i in unknown)):return out
            if rules.spray(old,p,a):
                # Original ApplyPowerAction skips a dying target. The kernel counts the
                # Angry proc of the lethal normal hit, while its queued Strength is canceled.
                corrections={i:actors[i]['powers'].get('STRENGTH',0)-actors[i]['powers'].get('ANGRY',0)
                             for i in unknown if actors[i]['powers'].get('ANGRY')}
            elif not (rules.theft_explosion(old,p,a) or rules.poisoned_turn(old,p,a)):return out
            proved|=unknown
        if not unusual or not unusual<=proved or out.action_gaps!=('death_boundary_unknown',):return out
        hand=trace['input']==2 and raw.hand_order.active
        if (frame.action_gaps or frame.policy_mask!=frame.supported_actions or not (hand or trace['input']==1 and not trace['queue'])
                or not battle.checked_bindings(frame,raw,env,dead,hand)):return out
        if hand and raw.hand_order.selected:return out
        state=list(out.state.vector)
        for i in dead:
            start=993+52*i
            if old is not None and old.actors[i]['hp']==0:
                state[start+10:start+52]=[0]*42
            elif i in corrections:
                state[start+battle.STATUS['STRENGTH']]=corrections[i]
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=frame.supported_actions,
                               policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._gremlin_thief_proof=True
    return owner
