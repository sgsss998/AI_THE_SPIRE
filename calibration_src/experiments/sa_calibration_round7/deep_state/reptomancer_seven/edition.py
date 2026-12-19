"""Install verified Reptomancer body coordinates outside the published seven-target and smoke-clock interfaces."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from numbers import Integral
from pathlib import Path
from types import SimpleNamespace
from ... import timed_gifts
from ..reptomancer import session as narrow
from ...double_split import coordinates
from ...selection_inventory.smoke_clock.session import TAG as CLOCK
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from . import session,audit

TAG='+reptomancer-seven-positions-v1'

class Signed(session.Session):
    def _project(self,f):
        result=super()._project(f)
        self.public=replace(result,state=replace(result.state,state_version=result.state.state_version+TAG),
                            action_version=result.action_version+TAG)
        return self.public

    def step(self,action_id,*,frame_id,action_version,elapsed_ticks=1):
        with self._lock:
            if self.public is None or frame_id!=self.public.frame_id:raise StaleFrameError('Expired original target frame')
            if action_version!=self.public.action_version:raise InterfaceMismatch('Different original target coordinates')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or action_id not in self.reverse:
                raise UnverifiedSemanticsError('Selected target is no longer available')
            return self._project(self.delegate.step(self.reverse[action_id],frame_id=self.original.frame_id,
                        action_version=self.original.action_version,elapsed_ticks=elapsed_ticks))

def wrap(parent):
    @lru_cache(maxsize=1)
    def previous():
        old=parent.interface_signature()
        if old.actions!=224 or old.observation_dimension<3280 or not old.state_version.endswith(CLOCK):
            raise InterfaceMismatch('Expected seven original slots followed by the real escape clock')
        return old
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Signed(parent.make_session(e),e,previous().observation_dimension-107)
    @lru_cache(maxsize=1)
    def interface_signature():
        old=previous();sources=[__file__,session.__file__,audit.__file__,narrow.__file__,coordinates.__file__]
        h=sha256(b''.join(bytes.fromhex(sha256(Path(p).read_bytes()).hexdigest()) for p in sources)).digest()
        def bind(x):return sha256(x.encode()+h).hexdigest()
        return replace(old,state_version=old.state_version+TAG,action_version=old.action_version+TAG,
                       action_coordinates=old.action_coordinates+TAG,action_adapter_version=old.action_adapter_version+TAG,
                       state_sha256=bind(old.state_sha256),state_decoder_sha256=bind(old.state_decoder_sha256),
                       action_contract_sha256=bind(old.action_contract_sha256),action_source_sha256=bind(old.action_source_sha256))
    @lru_cache(maxsize=1)
    def checks():return audit.for_parent(parent.checks,previous().observation_dimension-107,TAG)
    return SimpleNamespace(__name__=parent.__name__+'.reptomancer',__file__=__file__,make_engine=parent.make_engine,
                           make_session=make_session,interface_signature=interface_signature,
                           checks=SimpleNamespace(audit_frame=lambda f:checks().audit_frame(f),audit_transition=lambda b,a,n:checks().audit_transition(b,a,n)))

edition=wrap(timed_gifts)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
