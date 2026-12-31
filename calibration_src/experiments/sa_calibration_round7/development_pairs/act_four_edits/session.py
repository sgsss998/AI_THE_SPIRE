"""Settle a single fourth-act elite's death and keep all independently bound controls for the survivor."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from ...deep_state.city_parties.session import inspector
from ...death_family import session as family
from ...death_family.thief_rewards.observation.build import build
from ...opening_inventory import version
from ...bonfire_offerings import Session as Projected
from silent_env.observation import schema
from .terminal import settle
HERE=Path(__file__).resolve().parent
TAG='+fourth-surviving-elite-v1'
NAMES=('SPIRE_SHIELD','SPIRE_SPEAR')
IDS=tuple(family.MONSTERS[n]+1 for n in NAMES)
CHECK=inspector(NAMES,NAMES,('ARTIFACT',))
SURROUNDED=898+next(i for i,z in enumerate(next(b['fields'] for b in schema()['base_blocks'] if b['name']=='player')) if z['name']=='status_surrounded')
@lru_cache
def physical():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'surrounded.cpp','_r7_fourth_clear_surrounded')
def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','owner','_owner','base') if k in vars(layer)),None)
        if layer is None:raise ValueError('No battle decision owner')
    pages=layer.pages
    if pages._source is not None:raise ValueError('Install before first decision')
    previous=pages._publish
    def publish(f):
        before=pages._source;out=previous(f);v=f.state.vector
        if (before is None or f.done or f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions
                or v[4:8]!=(4,20,9,1) or before.state.vector[3:10]!=v[3:10] or (v[993],v[1045])!=IDS or
                out.action_gaps!=('death_boundary_unknown',) or any(out.supported_actions)):return out
        engine=pages._backing;raw=engine._raw;core=engine._source._env
        if raw is not engine._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
        w=family.r3.ordinary.observer().inspect(core);casualties=CHECK(f,w)
        if not casualties or len(casualties[0])!=1 or casualties[1] or any(v[17:22]):return out
        dead=casualties[0][0]
        hand=raw.hand_order.active and w['input']==2
        if hand:
            sel=raw.choice_metadata['selection']
            if (sel['task_name']!='DISCARD' or sel['pick_count']!=1 or any(v[17:22]) or
                not sel['multi_task'] or not sel['combat_select_active'] or w['queue'] not in (1,2,3)):return out
        elif w['input']!=1 or w['queue']:return out
        if not family.checked_bindings(f,raw,core,{dead},hand):return out
        physical().release(core,f.engine_steps,1-dead)
        main=list(out.state.vector);main[SURROUNDED]=0
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(main)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
def wrap(parent):
    class Public(Projected):
        def project(self,f):
            self.latest=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
            return self.latest
        def step(self,action,*,frame_id,action_version):
            with self._lock:
                previous=getattr(self,'latest',None)
                after=self.delegate.step(action,frame_id=frame_id,action_version=action_version)
                return self.project(settle(previous,action,after,IDS))
    def make_session(e=None):
        e=parent.make_engine() if e is None else e
        return Public(attach(parent.make_session(e)),e)
    @lru_cache
    def signature():
        root='development_pairs/act_four_edits/'
        return version(parent.interface_signature(),make_session,TAG,(root+'session.py',root+'surrounded.cpp',root+'terminal.py'))
    return SimpleNamespace(__name__=parent.__name__+'.surviving_elite',make_engine=parent.make_engine,make_session=make_session,checks=parent.checks,interface_signature=signature)
