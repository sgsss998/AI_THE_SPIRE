"""On a reviewed permanent upgrade preview, Cancel restores the current selectable cards."""
from dataclasses import replace
from numbers import Integral
from .session import PermanentGridEngine, positions, witness
from silent_env.action193 import POLICY_VERSION
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError

VERSION='+public-permanent-upgrade-preview-cancel-v1'

class PermanentPreviewCancelMixin:
    def _show_upgrade(self):
        f=super()._show_upgrade()
        if f.page=='PERMANENT_UPGRADE_CONFIRM':
            if f.policy_mask is not None or not f.supported_actions[172] or f.supported_actions[173]:
                raise InterfaceMismatch('Expected the reviewed, single-card confirm page')
            actions=list(f.supported_actions);actions[173]=True
            self._current=replace(f,supported_actions=tuple(actions))
            return self._current
        return f

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current;u=getattr(self,'_upgrade',None)
            if (f is None or u is None or f.page!='PERMANENT_UPGRADE_CONFIRM'
                    or isinstance(action_id,bool) or not isinstance(action_id,Integral) or action_id!=173):
                return super().step(action_id,frame_id=frame_id,action_version=action_version)
            if frame_id!=f.frame_id or self._raw is not u.raw or self._source._current is not u.raw:
                raise StaleFrameError('Cancellation belongs to the currently selected card only')
            if action_version!=POLICY_VERSION:
                raise InterfaceMismatch('Expected A193')
            if (not f.supported_actions[173] or u.selected is None or u.next_map is not None or
                f.engine_steps!=self._source._env.steps or u.base.engine_steps!=f.engine_steps or
                positions(u.raw,u.base,self._source._backend,witness().describe(self._source._env))!=u.positions):
                raise InterfaceMismatch('Upgrade preview changed before cancel')
            u.selected=None
            return self._show_upgrade()

class CancelEngine(PermanentPreviewCancelMixin,PermanentGridEngine):
    pass

def make_session():
    from silent_env import silent_a20
    return silent_a20.make_session(CancelEngine())
