"""Release only hand-selection menus whose entire set of bottle and card inputs is known."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ...bonfire_offerings import Session
from ...death_family import session as battle
from ...selection_inventory.belt import GAP as BELT_GAP
from ...special_loot.smoke import SMOKE
from ..registered_unified_candidate import edition as base

HERE=Path(__file__).resolve().parent
TAG='+retail-boss-smoke-hand-v1'
BOSSES={battle.MONSTERS[k]+1 for k in ('THE_GUARDIAN','HEXAGHOST')}
FILES=('edition.py','geometry.py','gym_env.py','../registered_dagger_roster/integration.py')


def boss_smoke(engine,frame):
    if frame.done or frame.page!='DELEGATED' or BELT_GAP not in frame.action_gaps:return False
    v=frame.state.vector
    raw=engine._raw
    if (v[5:8]!=(20,9,1) or raw is None or raw is not engine._source._current
            or v[993] not in BOSSES or v[994]<=0 or not v[999] or any(v[1045:1253])
            or v[993:1253]!=raw.raw_base[993:1253] or raw.engine_steps!=frame.engine_steps
            or engine._source._env.steps!=frame.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return False
    slots={i for i,w in enumerate(v[17:22]) if w}
    if (not slots or not 1<=int(v[16])<=5 or max(slots)>=v[16] or v[16:22]!=raw.raw_base[16:22]
            or any(v[17+i]!=SMOKE for i in slots)):return False
    sel=raw.choice_metadata['selection'];order=raw.hand_order
    if (not order.active or not sel['multi_task'] or not sel['combat_select_active'] or sel['input_state']!=2
            or sel['task_name']!='DISCARD' or sel['pick_count']!=1 or sel['can_pick_zero'] or sel['can_pick_any_number']
            or tuple(sel['selected_original_slots_in_order'])!=order.selected or len(order.selected)>1):return False
    count=len(raw.choice_metadata['choices'])
    if not 1<=count<=10 or sorted(order.selected+order.remaining)!=list(range(count)):return False
    expected={105+i for i in slots}|set(range(110,110+len(order.remaining)))
    if order.selected:expected.update((172,179))
    if {i for i,on in enumerate(frame.supported_actions) if on}!=expected:return False
    live=battle.r3.ordinary.observer().inspect(engine._source._env)
    if not live['in_battle'] or live['over'] or not live['undecided'] or live['input']!=2 or live['physical_order']!=[0]:return False
    enemy,=live['rows']
    return (battle.MONSTERS[enemy['id']]+1==v[993] and enemy['targetable'] and enemy['hp']==v[994]
            and enemy['max']==v[995] and not any(enemy[k] for k in ('half_dead','escaping','will_escape')))


class Public(Session):
    def project(self,f):
        if boss_smoke(self.engine,f):
            gaps=tuple(g for g in f.action_gaps if g!=BELT_GAP)
            f=replace(f,action_gaps=gaps,policy_mask=None if gaps else f.supported_actions)
        self.public=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        return self.public

    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self.public.frame_id!=frame_id:raise StaleFrameError('Expired hand selection')
            return self.public.policy_mask


def clean(f):
    if not f.state.state_version.endswith(TAG):raise InterfaceMismatch('Expected the hand-bottle rules')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.removesuffix(TAG)))


def wrap(parent):
    old=parent.interface_signature()
    if old.observation_dimension!=3657 or old.actions!=224 or TAG in old.state_version:
        raise InterfaceMismatch('Incompatible hand-bottle parent')
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        h=sha256()
        for name in FILES:
            h.update(name.encode());h.update(sha256((HERE/name).read_bytes()).digest())
        def pin(v):return sha256(v.encode()+h.digest()).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),
                   state_decoder_sha256=pin(old.state_decoder_sha256),action_source_sha256=pin(old.action_source_sha256),
                   action_adapter_version=old.action_adapter_version+TAG)
    checks=SimpleNamespace(audit_frame=lambda f:parent.checks.audit_frame(clean(f)),
        audit_transition=lambda b,a,n:parent.checks.audit_transition(clean(b),a,clean(n)))
    return SimpleNamespace(__name__=parent.__name__+'.hand_bottles',__file__=__file__,parent_edition=parent,
        make_engine=parent.make_engine,make_session=make_session,interface_signature=signature,checks=checks)


runtime=wrap(base)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
