"""Isolated experiment, loaded explicitly; current released evaluator never imports this file."""
from dataclasses import replace

from experiments.compact_silent_a20.neow_treasure.session import ReviewedEngine, ReviewedSession
from experiments.public_hand_fees.session import SUFFIX
from experiments.reward_ui_adapter.adapter import Unsupported, require
from experiments.treasure_reward_640.session import ChestRewards, TreasureSetup, SOURCE, IDS, bound_rows, opening
from silent_env.silent_a20 import _base_session
from silent_env.observation import schema
from silent_env.policy_actions import POLICY_VERSION

FLEX = schema()['enums']['Potion']['FLEX_POTION'] + 1
TAG = '+candidate-chest-flex-discard-v1'

class FlexChest(ChestRewards):
    def eligible(self):
        source=self.provider.delegate._current
        return (self.packet.base[16:22]==(2,FLEX,0,0,0,0) and self.packet.mask146[75] and
                source is not None and any(b.policy_id==105 and b.simulator_id==75 for b in source.action_bindings)
                and self.provider.peek()==self.packet)

    def _publish(self):
        super()._publish()
        if self.eligible():
            self._actions[105]=('discard',75)
            view=self.view.policy
            self.view=replace(self.view,policy=replace(view,
                mask189=tuple(i==105 or b for i,b in enumerate(view.mask189)),
                unknown_actions=tuple(i for i in view.unknown_actions if i!=105)))

    def step(self,action,*,token):
        if action!=105:
            return super().step(action,token=token)
        core=self.provider.delegate
        with core._lock,self.provider.backend._lock:
            require(self.active and self.frame().token==token and self.eligible(), 'Stale or unsupported chest discard')
            packet=self.packet
            require(self.provider.backend._env.is_valid(75),'Unbound engine discard')
            self.active=False
            core.step(105,frame_id=core._current.frame_id,action_version=POLICY_VERSION)
            new=self.provider.peek()
            rows=bound_rows(self.provider,new)
            require(new.step_count==packet.step_count+1 and packet.base[17]==FLEX and new.base[17]==0
                    and new.base[:17]==packet.base[:17] and new.base[18:]==packet.base[18:]
                    and not new.mask146[75] and new.mask146[81:]==packet.mask146[81:]
                    and new.event==packet.event and new.relic_ids==packet.relic_ids and rows==self.rows,
                    'The exact slot, linked rewards, or restored chest content differs')
            self.packet,self.rows,self.active=new,rows,True
            self._publish()
            return self.frame()

class FlexSetup(TreasureSetup):
    def _capture(self,source):
        if (self._ordinary_run and self._reward is None and opening(self._prior,source)
                and source.state.vector[16:22]==(2,FLEX,0,0,0,0)):
            try:
                self._reward=FlexChest(self._provider)
            except Unsupported:
                pass
        return super()._capture(source)

class FlexEngine(ReviewedEngine):
    setup_class=FlexSetup

    def _sync(self, frame, proof):
        f=super()._sync(frame,proof)
        version=f.state.state_version.removesuffix(SUFFIX)+TAG+SUFFIX
        self._current=replace(f,state=replace(f.state,state_version=version))
        return self._current

def complete_reviewed_mask(frame):
    if (frame.page!='COMBAT_REWARD' or frame.policy_mask is not None or
            set(frame.action_gaps)!={'native_reward_legal_oracle_partial',SOURCE}):
        return frame
    v=frame.state.vector
    if (v[4:10]!=(1,20,2,0,6,0) or v[16:22]!=(2,FLEX,0,0,0,0)
            or v[23]!=2 or v[32:36]!=(IDS['RING_OF_THE_SNAKE'],0,IDS['NEOWS_LAMENT'],2)):
        return frame
    rows=tuple(tuple(v[i:i+6]) for i in range(322,706,6) if any(v[i:i+6]))
    gold=(4,24,0,0,0,1)
    relic=(2,IDS['DREAM_CATCHER'],0,0,0,1)
    key=(5,2,IDS['DREAM_CATCHER'],0,0,1)
    if rows not in ((gold,relic,key),(gold,),()):
        return frame
    expected=tuple(i in (105,171) or 110<=i<110+len(rows) for i in range(193))
    if frame.supported_actions!=expected:
        return frame
    return replace(frame,policy_mask=expected,action_gaps=())

class CandidateSession(ReviewedSession):
    def step(self,*args,**kwargs):
        with self._lock:
            self._frame=complete_reviewed_mask(super().step(*args,**kwargs))
            return self._frame

def make_engine():
    return FlexEngine()

def make_session(engine=None):
    if engine is None:
        engine=make_engine()
    if not isinstance(engine,FlexEngine):
        raise TypeError('Expected the Flex chest candidate engine')
    return CandidateSession(_base_session(engine))

session = make_session
