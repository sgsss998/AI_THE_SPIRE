"""Keep the stolen purse distinct from the ordinary gold reward until each is claimed."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.policy_event_integration.session import load_extension
from experiments.reward_discard193.session import DiscardEngine, DiscardSetup, DiscardReward
from experiments.reward_mask_parity193.session import RewardMaskSession, project, SCREENS
from experiments.reward_sources193.session import LooterUI, double_page
from experiments.reward_ui_adapter.adapter import RewardSession, START, END, WIDTH, GOLD, require
from silent_env.action193 import POLICY_VERSION

HERE=Path(__file__).resolve().parent
BUILD=HERE/'build/f6cb6dd2-0333-44eb-9181-4a3d3a1ada8f/BUILD.json'
PIN='b1758ac41f2868da217bce19159345c1f9a41bddcdd88adef5504e1358fbf905'

@lru_cache
def kernel():
    return load_extension(BUILD,PIN)

def rows(v):
    return [v[j:j+WIDTH] for j in range(START,END,WIDTH) if any(v[j:j+WIDTH])]

class NongoldProvider:
    """The ordinary reward adapter handles cards, potions and exit against the same engine."""
    def __init__(self,raw):
        self.raw=raw
        packet=raw.peek()
        first,other,_=double_page(packet)
        self.gold=[(first[1],1),(other[GOLD][0][1][1],0)]
        self.peek()

    def without_gold(self,packet):
        if packet.base[6]==5:return packet
        base=list(packet.base);mask=list(packet.mask146)
        for i,(amount,_) in enumerate(self.gold):
            pos=START+WIDTH*i
            require(tuple(base[pos:pos+WIDTH])==(GOLD,amount,0,0,0,1) and mask[81+i],
                    'Expected the original physical gold slot')
            base[pos:pos+WIDTH]=[0]*WIDTH;mask[81+i]=0
        require(not any(base[j]==GOLD for j in range(START,END,WIDTH)),'Untracked gold row')
        return replace(packet,base=tuple(base),mask146=tuple(mask))

    def peek(self):
        return self.without_gold(self.raw.peek())

    def step(self,eid):
        return self.without_gold(self.raw.step(eid))

    def claim(self,index,core):
        raw=self.raw
        with core._lock, raw.backend._lock:
            before=raw.peek()
            self.without_gold(before)
            amount,_=self.gold[index]
            keep=[*self.gold[:index],*self.gold[index+1:]]
            physical=raw.backend._current
            eid=81+index
            ref=physical.choice_metadata['choices'][index]
            require(core is raw.delegate and core._current.frame_id==physical.frame_id and ref['kind_name']=='GOLD' and
                    ref['legal'] and ref['slot']==index and ref['source_ref']['container']=='displayed_reward_actions'
                    and ref['source_ref']['public_slot']==index and ref['sim_action']==eid and ref['parameters'][0]==amount,
                    'Unbound displayed gold row')
            if len(self.gold)==2:
                core._current=raw.backend._current=None
                require(kernel().claim(raw.backend._env,before.step_count,index,*[int(x[0]) for x in self.gold]),
                        'Indexed gold engine refused the current action')
                captured=raw.backend._capture()
                core._current=getattr(core,'project_captured',_model_frame)(captured)
                after=raw.peek()
            else:
                after=raw.step(eid)
            b,a=before.base,after.base
            expected_rows=rows(b);del expected_rows[index]
            require(after.step_count==before.step_count+1 and after.relic_ids==before.relic_ids and after.event==before.event
                    and a[2]==b[2]+amount and a[:2]==b[:2] and a[3:START]==b[3:START] and a[END:]==b[END:]
                    and rows(a)==expected_rows,'Wrong gold claim, residual order or player assets')
            self.gold=keep
            return self.without_gold(after)

class GoldPage:
    def __init__(self,original,core):
        self.provider=NongoldProvider(original.p)
        self.core=core
        self.ordinary=RewardSession(self.provider)
        self.controls=DiscardReward(self.ordinary,core)

    def _bindings(self):
        inner=self.controls._actions
        count=0 if self.ordinary._open else len(self.provider.gold)
        mapped={a+count if 110<=a<170 else a:(a,effect) for a,effect in inner.items()}
        mapped.update({110+i:(None,('gold',81+i)) for i in range(count)})
        return mapped

    @property
    def _actions(self):
        return {pub:entry[1] for pub,entry in self._bindings().items()}

    def frame(self):
        parent=self.controls.frame()
        if self.ordinary._open or not self.provider.gold:return parent
        count=len(self.provider.gold)
        policy=parent.policy
        base=list(policy.base1761);shift=count*WIDTH
        require(not any(base[END-shift:END]),'Cannot fit displayed rewards and public card memory')
        base[START+shift:END]=base[START:END-shift]
        base[START:START+shift]=[item for value,stolen in self.provider.gold for item in (GOLD,value,stolen,0,0,1)]
        moves=self._bindings()
        return replace(parent,policy=replace(policy,base1761=tuple(base),mask189=tuple(int(i in moves) for i in range(189)),
            unknown_actions=tuple(a+count if 110<=a<170 else a for a in policy.unknown_actions)))

    def step(self,action,*,token):
        ui=self.ordinary
        with ui._lock:
            require(ui._active and token==ui.frame().token and self.provider.peek()==ui._packet,'Stale reward page')
            require(action in self._bindings(),'Unknown reward action')
            inner,_=self._bindings()[action]
            if inner is not None:
                result=self.controls.step(inner,token=token)
                return self.frame() if ui._active else result
            ui._active=False;ui._epoch+=1
            ui._packet=self.provider.claim(action-110,self.core)
            ui._publish()
            ui._active=True
            return self.frame()

class GoldSetup(DiscardSetup):
    def _capture(self,source):
        f=super()._capture(source)
        if (self._ordinary_run and type(self._reward) is LooterUI and self._reward.follow is None
                and f.page=='COMBAT_REWARD' and source.state.vector[16:22]==(2,0,0,0,0,0)):
            self._reward=GoldPage(self._reward,self._delegate)
            self._current=replace(f,supported_actions=tuple(map(bool,self._reward.frame().policy.mask189)))
        return self._current

class GoldEngine(DiscardEngine):
    setup_class=GoldSetup

class GoldMaskSession(RewardMaskSession):
    def _publish(self,frame,ordinary):
        frame=super()._publish(frame,ordinary)
        if not self._active or self._proof or frame.page!='COMBAT_REWARD':return frame
        v=frame.state.vector
        # After regular gold is taken first, the only remaining gold still carries its visible stolen label.
        if v[322:328]!=(GOLD,v[323],1,0,0,1) or v[328]==GOLD:return frame
        standard=v[:324]+(0,)+v[325:]
        proof=project(replace(frame,state=replace(frame.state,vector=standard)))
        if proof is None:return frame
        self._proof=proof
        gaps=tuple(g for g in frame.action_gaps if g not in SCREENS)
        if not proof.complete_execution:gaps+=('real_reward_inventory_actions_lack_verified_transitions',)
        self._frame=replace(frame,policy_mask=proof.game_mask if proof.complete_execution else None,action_gaps=gaps)
        return self._frame

def make_session(backing=None):
    from silent_env.silent_a20 import SilentA20Session,bind_death_settlement
    from experiments.ordinary_events193.session import EventSession
    if backing is None:backing=GoldEngine()
    if not isinstance(backing,GoldEngine):raise TypeError('Expected a gold-index-aware game')
    return GoldMaskSession(bind_death_settlement(SilentA20Session(EventSession(backing))))
