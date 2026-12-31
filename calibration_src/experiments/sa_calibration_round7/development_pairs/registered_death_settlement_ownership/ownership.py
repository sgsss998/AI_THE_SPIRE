"""Resolve overlapping death settlements using the specialized handler's actual receipt."""
from threading import RLock
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_death_queue_families import barrier
from ..registered_louse_choke import session as choke

def choke_owner(source,raw,action):
    if (not getattr(source,'_registered_choke_physics',False) or type(action) is not int or not 0<=action<60 or
            not any(r[0] in choke.previous.LOUSE and r[6] and r[3]>0 and 0<r[1]<=r[choke.CHOKED] for r in choke.ROWS(raw.raw_base))):
        return None
    binding=next((b for b in raw.bindings if b.policy_id==action and b.operation=='fixed'),None)
    if not binding or not raw.backend_mask[binding.simulator_id]:return None
    copy=source._env.clone()
    if not copy.is_valid(binding.simulator_id):return None
    replica=SimpleNamespace(_env=copy,_lock=RLock(),_current=raw,_capture=lambda:None)
    def execute(a,*,frame_id):
        if a!=action or frame_id!=raw.frame_id or not copy.step(binding.simulator_id):raise ValueError('Independent settlement input changed')
        return replica._capture()
    replica.step=execute
    choke.install_physics(SimpleNamespace(_source=replica))
    replica.step(action,frame_id=raw.frame_id)
    receipt=getattr(replica,'_last_registered_choke',None)
    if receipt and receipt[0]==raw.engine_steps+1 and receipt[0]==copy.steps:return receipt[1]

def install(engine):
    src=engine._source
    if getattr(src,'_registered_owner_aware_block',False):return engine
    if getattr(src,'_registered_dying_block',False):raise ValueError('Install the ownership-aware block rule in the original block-rule position')
    def owning(v,action):
        raw=src._current
        if raw is None or v is not raw.raw_base:return ()
        owned=list(barrier.original_curl.candidates(v,action))
        slot=choke_owner(src,raw,action)
        if slot is not None:
            owned.append((slot,));src._r7_last_choke_ownership=(raw.engine_steps+1,slot)
        return tuple(owned)
    bind(barrier.install,original_curl=SimpleNamespace(candidates=owning))(engine)
    src._registered_owner_aware_block=True
    return engine
