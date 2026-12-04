"""Keep the previously signed state projections while restoring target rights on the leader's long formations."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ....bonfire_offerings import Session as Projected
from ....opening_inventory import version
from ...gremlin_second_summon import candidate as seven
from .. import candidate as live,session
from silent_env.interface import InterfaceMismatch

TAG='+r7-occupied-gremlins-preserve-state-projections-v1'
PINS=('development_pairs/gremlin_live_targets/wide/restore.py','development_pairs/gremlin_live_targets/wide/inner.py')

def tap(owner,engine):
    layer=owner
    while not isinstance(layer,session.leader.Session):
        layer=next((vars(layer)[k] for k in ('delegate','owner','base') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Gremlin decision adapter not installed')
    previous=layer._publish
    def publish(f):
        out=previous(f);engine._r7_original_gremlin_projection=None
        if not f.done and session.leader.encounter(f.state.vector):
            w=session.family.r3.ordinary.observer().inspect(engine._source._env)
            if len(w['physical_order'])>=7:
                engine._r7_original_gremlin_projection=(f.frame_id,f.state,out.state)
        return out
    layer._publish=publish
    return owner

def wrap(parent):
    def tapped(engine=None):
        e=parent.make_engine() if engine is None else engine
        return tap(parent.make_session(e),e)
    proxy=SimpleNamespace(__name__=parent.__name__,__file__=parent.__file__,make_engine=parent.make_engine,
                          make_session=tapped,interface_signature=parent.interface_signature,checks=parent.checks)
    extended=live.wrap(seven.wrap(proxy))
    class Public(Projected):
        def project(self,f):
            v=f.state;retained=getattr(self.engine,'_r7_original_gremlin_projection',None)
            if retained is not None:
                frame_id,before,after=retained
                if (before.state_version!=after.state_version and v.state_version.startswith(before.state_version)
                    and not v.state_version.startswith(after.state_version)):
                    if len(before.vector)!=len(after.vector) or before.vector!=after.vector:
                        changed=[i for i,(a,b) in enumerate(zip(before.vector,after.vector)) if a!=b]
                        raise InterfaceMismatch(f'Prior Gremlin projection has nontrivial field changes: {changed}')
                    v=replace(v,state_version=after.state_version+v.state_version[len(before.state_version):])
            return replace(f,state=replace(v,state_version=v.state_version+TAG))
    def make_session(engine=None):
        e=extended.make_engine() if engine is None else engine
        return Public(extended.make_session(e),e)
    @lru_cache
    def signature():return version(extended.interface_signature(),make_session,TAG,PINS)
    return SimpleNamespace(__name__=parent.__name__+'.preserved_gremlin_projection',__file__=__file__,
        make_engine=parent.make_engine,make_session=make_session,interface_signature=signature,checks=extended.checks)
