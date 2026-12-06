"""Check the wheel spin and its original tier/pool result before exposing a physical relic and Proceed."""
from dataclasses import dataclass,replace
import json
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.reward_ui_adapter.adapter import Unsupported
from ...event_rewards import session as prize
from ...opening_edges.shrine.session import observer
from ...shop_range.followup.effects import Sequence
from ...grids.session import EVENT

WHEEL=EVENT['WHEEL_OF_CHANGE']
LIMITS={int(rid):rule['maximum_floor'] for rid,rule in json.loads(Path(__file__).with_name('ALLOW.json').read_bytes()).items()}
COUNTERS=dict.fromkeys(LIMITS,0)
def eligible(item,floor):
    return item in LIMITS and (LIMITS[item] is None or floor<=LIMITS[item])
MASK=(1<<64)-1
def words(record):
    n,a,b=record
    return int(a)&MASK,int(b)&MASK,int(n)
def wheel(f):
    if f is None or f.done or f.page!='DELEGATED':return False
    v=f.state.vector
    return (v[0]>0 and v[3]>0 and v[4]==2 and v[5:10]==(20,1,0,3,WHEEL) and v[322:328]==(8,0,0,0,0,1)
        and not any(v[17:22]) and f.supported_actions[110])

@dataclass(frozen=True)
class Spin:
    raw:object
    steps:int
    seed:int
    floor:int
    kind:str
    item:int
    relic_end:tuple
    misc_end:tuple
    pools:tuple

def settle(captured,live):
    if (not captured or live['seed']!=captured.seed or live['steps']!=captured.steps+1 or live['floor']!=captured.floor
        or words(live['all_rng'][6])!=captured.misc_end or words(live['all_rng'][11])!=captured.relic_end):return False
    for kind,pool in captured.pools:
        expected=pool[1:] if kind==captured.kind else pool
        if tuple(live[kind])!=expected:return False
    return True

class WheelPrize(prize.EventRewards):
    _publish=_local_dependencies(prize.EventRewards._publish,IMMEDIATE=COUNTERS)
    step=_local_dependencies(prize.EventRewards.step,IMMEDIATE=COUNTERS,STRAWBERRY={})

def reward(e):
    from ...development_rewards.late_gaps.menus import EventBelt
    receipt=e._inner.delegate._reward
    return receipt.reward if isinstance(receipt,EventBelt) else receipt

def project(f,e):
    if f.page!='COMBAT_REWARD' or set(f.action_gaps)-{'native_reward_legal_oracle_partial'}:return f
    receipt=reward(e)
    if (not isinstance(receipt,WheelPrize) or not receipt.active or receipt.packet.step_count!=f.engine_steps
        or receipt.frame().policy.unknown_actions or set(receipt._actions)!={i for i,on in enumerate(f.supported_actions) if on}):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())

def install(engine):
    owned=engine._inner.delegate;old=owned._capture;prior=engine.step;mark=None;committing=None
    def capture(frame):
        nonlocal committing
        before=owned._prior;out=old(frame)
        if (committing is None or before is None or frame.done or out.page!='REWARD_UNVERIFIED' or owned._reward is not None
            or before.engine_steps+1!=frame.engine_steps or before.engine_steps!=committing.steps):return out
        v,w=before.state.vector,frame.state.vector
        if (v[6:10]!=(1,0,3,WHEEL) or w[6:10]!=(2,0,3,0) or w[:6]!=v[:6] or w[10:26]!=v[10:26]
            or w[32:112]!=v[32:112] or w[706:898]!=v[706:898] or w[322:334]!=(2,committing.item,0,0,0,1,6,0,0,0,0,1)
            or committing.item in dict(prize.events.relics(v)) or not 0<v[23]<40 or not settle(committing,observer().audit(engine._source._env))):return out
        try:receipt=WheelPrize(owned._provider,owned._delegate,(prize.RELIC,1))
        except Unsupported:return out
        if set(receipt._actions)!={110,171}:return out
        owned._reward=receipt
        return old(frame)
    owned._capture=capture
    def advance(a,*,frame_id,action_version):
        nonlocal mark,committing
        with engine._lock:
            f=engine._current
            if a!=110 or not wheel(f) or frame_id!=f.frame_id or action_version!=f.action_version or engine._raw is not engine._source._current:
                result=prior(a,frame_id=frame_id,action_version=action_version);mark=None;return result
            before=observer().audit(engine._source._env);start=words(before['all_rng'][6]);stream=Sequence(start);spin=stream.integer(6)
            armed=mark and mark.raw is engine._raw and mark.steps==f.engine_steps
            committing=mark if armed else None
            try:result=prior(a,frame_id=frame_id,action_version=action_version)
            finally:committing=None
            mark=None
            if (not armed and spin==1 and wheel(result) and result.engine_steps==f.engine_steps+1 and result.state.vector[:6]==f.state.vector[:6]):
                after=observer().audit(engine._source._env)
                if (after['steps']!=result.engine_steps or words(after['all_rng'][6])!=stream.state()
                    or before['all_rng'][11]!=after['all_rng'][11] or any(before[k]!=after[k] for k in ('common','uncommon','rare'))):return result
                relic=Sequence(words(after['all_rng'][11]));roll=relic.integer(100);kind='common' if roll<50 else 'uncommon' if roll<83 else 'rare'
                if after[kind] and eligible(after[kind][0],after['floor']):
                    mark=Spin(engine._raw,result.engine_steps,after['seed'],after['floor'],kind,after[kind][0],relic.state(),stream.state(),tuple((k,tuple(after[k])) for k in ('common','uncommon','rare')))
            return result
    engine._wheel_mark=lambda:mark
    engine.step=advance
    return engine

def supported_start(engine,f):
    if not wheel(f) or f.state.vector[4]!=2 or engine._raw is not engine._source._current or engine._raw.engine_steps!=f.engine_steps:return False
    live=observer().audit(engine._source._env)
    if Sequence(words(live['all_rng'][6])).integer(6)!=1:return False
    tier=Sequence(words(live['all_rng'][11])).integer(100);kind='common' if tier<50 else 'uncommon' if tier<83 else 'rare'
    return bool(live[kind] and eligible(live[kind][0],live['floor']) and live[kind][0] not in dict(prize.events.relics(f.state.vector)))

def phase(f,stage):
    v=list(f.state.vector);v[2968:3114]=[2,stage]+[0]*144
    if stage==2:v[2970]=64;v[2977]=100
    return replace(f,page=('WHEEL_PLAY','WHEEL_SPIN','WHEEL_RELIC_PRIZE')[stage],state=replace(f.state,vector=tuple(v)))


def leave(mapped,offer):
    from uuid import uuid4
    v=list(mapped.state.vector);old=offer.state.vector
    v[6:10]=old[6:10];v[26:29]=[0,0,0];v[322:706]=[8,0,0,0,0,1]+[0]*378;v[1769]=1
    v[2683:2748]=[2]+[0]*64;v[2968:3114]=[2,3]+[0]*144
    legal=tuple(j==110 for j in range(len(mapped.supported_actions)))
    return replace(mapped,page='WHEEL_RELIC_LEAVE',frame_id=str(uuid4()),state=replace(mapped.state,vector=tuple(v)),supported_actions=legal,policy_mask=legal,action_gaps=())
