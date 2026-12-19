"""Settle Curl Up against the death state before publishing the next combat input."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..gremlin_thieves.probe import FIELD
from ..following_combat.session import CARDS
from ...death_family import session as battle
from ...death_family.thief_rewards.observation.build import build

CURL=battle.STATUS['CURL_UP']
LOUSE={battle.MONSTERS[x]+1 for x in ('RED_LOUSE','GREEN_LOUSE')}
# Original damage, upgraded damage, hits, and whether this attack targets the entire group.
CARDSPEC={CARDS[k]+1:v for k,v in {
    'STRIKE_GREEN':(6,9,1,False),'DAGGER_SPRAY':(4,6,2,True),
    'DRAMATIC_ENTRANCE':(8,12,1,True),'DIE_DIE_DIE':(13,17,1,True)}.items()}
@lru_cache
def editor():
    with TemporaryDirectory() as d:return build(d,Path(__file__).with_name('settle.cpp'),'_registered_louse_exits')

def candidates(v,a):
    if type(a) is not int or not 0<=a<60 or v[5:8]!=(20,9,1) or v[FIELD['status_weak']]:return ()
    pos,hand=divmod(a,10)
    start=1253+6*hand;spec=CARDSPEC.get(v[start])
    if spec is None:return ()
    basic,up,hits,group=spec
    if group!=(pos==0):return ()
    damage=(up if v[start+1] else basic)+int(v[FIELD['status_strength']])
    if damage<=0 or any(v[FIELD[k]] for k in ('status_a_thousand_cuts','status_panache') if k in FIELD):return ()
    found=[]
    for j,m in enumerate(battle.r3.ordinary.rows(v)):
        if not ((group or j==pos-1) and m[0] in LOUSE and m[6] and m[3]==0 and 0<m[1]<=hits*damage and m[CURL]>0):continue
        if any(m[off] for key,off in battle.STATUS.items() if key != 'CURL_UP'):continue
        found.append((j,int(m[0]),int(m[2]),int(m[CURL]),int(m[CURL])))
    return tuple(found)

def install(engine):
    src=engine._source
    if getattr(src,'_registered_death_curl',False):return engine
    original=src.step;capture=src._capture;pending=None
    def step(a,*,frame_id):
        nonlocal pending
        with src._lock:
            raw=src._current
            if raw is not None and frame_id==raw.frame_id:
                possible=candidates(raw.raw_base,a)
                binding=next((b for b in raw.bindings if b.policy_id==a and b.operation=='fixed'),None) if possible else None
                if binding is not None and raw.backend_mask[binding.simulator_id]:
                    trial=src._env.clone()
                    if trial.is_valid(binding.simulator_id) and trial.step(binding.simulator_id) and not trial.done:
                        after=battle.r3.ordinary.rows(tuple(trial.observe()))
                        dead=tuple(r for r in possible if after[r[0]][0]==r[1] and after[r[0]][2]==r[2] and not after[r[0]][1] and
                                   not after[r[0]][6] and after[r[0]][3]==r[4] and not after[r[0]][CURL])
                        if dead and editor().restore_curl_on_dead(trial,dead):pending=(raw.engine_steps+1,dead)
            try:return original(a,frame_id=frame_id)
            finally:pending=None
    def inspect():
        nonlocal pending
        if pending and src._env.steps==pending[0]:
            _,dead=pending;pending=None
            if not editor().restore_curl_on_dead(src._env,dead):raise RuntimeError('Physical death differs from its independent clone')
        return capture()
    src.step=step;src._capture=inspect;src._registered_death_curl=True
    return engine
