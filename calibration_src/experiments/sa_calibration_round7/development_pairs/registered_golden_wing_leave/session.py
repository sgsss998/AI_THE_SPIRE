"""Keep Golden Wing's result open while its actionable belt is available."""
from dataclasses import dataclass,fields,replace
from numbers import Integral
from uuid import uuid4
from experiments.reward_ui_adapter.model_env import ModelFrame
from experiments.policy_neow_cards.session import require
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...grids.session import EVENT
from ...shop_range.followup import effects
from ...event_results.session import relic_id,relics
from ..elite_modifiers.paired_orders import POTIONS

PAGE='GOLDEN_WING_LEAVE'
WING=EVENT['WING_STATUE']
FAIRY=next(i for i,p in POTIONS.items() if p=='FairyPotion')
HELD={relic_id(k) for k in ('RING_OF_THE_SNAKE','PEAR','MUMMIFIED_HAND')}

@dataclass(frozen=True)
class WingFrame(ModelFrame):
    wing_parent:object=None
    def __getattr__(self,key):
        if key.startswith('_') or key=='wing_parent':raise AttributeError(key)
        return getattr(self.wing_parent,key)

def control_set(v):
    out={110}
    for i,p in enumerate(v[17:17+int(v[16])]):
        if p:out.add(105+i)
        if p in effects.base.OUTSIDE:out.add(70+i)
    return out

def selected(e,f,a):
    if f is None or f.done or f.page!='DELEGATED' or a!=111:return False
    v=f.state.vector;raw=e._raw
    return bool(raw is e._source._current and raw.engine_steps==f.engine_steps and v[4:10]==(1,20,1,0,3,WING)
            and v[16:22]==(2,FAIRY,effects.BREW,0,0,0) and set(dict(relics(v)))==HELD
            and v[322:340]==(8,0,0,0,0,1,0,0,0,0,0,0,8,2,0,0,0,1)
            and [(b.policy_id,b.simulator_id) for b in raw.bindings if b.operation=='choose_event_option']==[(110,81),(111,83)]
            and not f.action_gaps and f.policy_mask is not None and f.supported_actions[a])

def shown(f):
    v=list(f.state.vector);v[6:10]=(1,0,3,WING);v[26:29]=(0,0,0)
    v[322:706]=[8,0,0,0,0,1]+[0]*378;v[1769]=1
    v[2683:2748]=[2]+[0]*64;v[2968:3114]=[2,1]+[0]*144
    wanted=control_set(v)
    require(all(f.supported_actions[a] for a in wanted if a!=110),'Wing result lost a physical inventory control')
    mask=tuple(a in wanted for a in range(len(f.supported_actions)))
    modified=replace(f,page=PAGE,frame_id=str(uuid4()),state=replace(f.state,vector=tuple(v)),supported_actions=mask,policy_mask=mask,action_gaps=())
    return WingFrame(**{x.name:getattr(modified,x.name) for x in fields(ModelFrame)},wing_parent=f)

def stream(e):
    return tuple(effects.reader().streams(e._source._env)[0])

def public_class(base,tag):
    class Public(base):
        def project(self,f):
            self._wing_raw=f
            self._wing_visible=replace(f,state=replace(f.state,state_version=f.state.state_version+tag))
            return self._wing_visible
        def display(self,physical):
            self.project(shown(physical))
            self._wing_raw=physical
            return self._wing_visible
        def real_action_mask(self,*,frame_id):
            frame=self._wing_visible
            if frame_id!=frame.frame_id:raise StaleFrameError('Expired Golden Wing decision')
            return frame.policy_mask
        def step(self,a,*,frame_id,action_version,**kwargs):
            with self._lock:
                view=self._wing_visible;under=self._wing_raw;before=under.state.vector
                if frame_id!=view.frame_id:raise StaleFrameError('Expired Golden Wing decision')
                if action_version!=view.action_version:raise InterfaceMismatch('Different Golden Wing coordinates')
                active=view.page==PAGE
                if active and (isinstance(a,bool) or not isinstance(a,Integral) or a not in control_set(before)):
                    raise UnverifiedSemanticsError('Unavailable Golden Wing result input')
                if active and a==110:return self.project(under)
                enter=not active and selected(self.engine,under,a)
                initial=stream(self.engine) if active or enter else None
                nxt=self.delegate.step(a,frame_id=under.frame_id,action_version=action_version,**kwargs)
                if not (enter or active):return self.project(nxt)
                w=nxt.state.vector
                require(nxt.page=='DELEGATED' and not nxt.done and nxt.engine_steps==under.engine_steps+1
                        and w[6:10]==(5,0,3,0) and nxt.policy_mask is not None and not nxt.action_gaps,
                        'Golden Wing result did not retain a fully bound physical map')
                if enter:
                    require(w[:6]==before[:6] and w[10:26]==before[10:26] and w[32:112]==before[32:112]
                            and w[706:898]==before[706:898] and stream(self.engine)==initial,'Leaving Golden Wing changed the character')
                elif 105<=a<110:
                    pos=17+a-105
                    require(bool(before[pos]) and w[pos]==0 and before[:pos]==w[:pos] and before[pos+1:]==w[pos+1:]
                            and stream(self.engine)==initial,'Discard changed another object or random stream')
                else:
                    slot=a-70
                    if before[17+slot]==effects.BREW:
                        require(effects.check_brew(before,w,slot,initial,stream(self.engine)),
                                'Golden Wing drink did not produce its physical potion rolls')
                    else:
                        require(effects.base.drank(before,w,slot) and stream(self.engine)==initial,
                                'Golden Wing drink did not settle its physical HP or belt')
                return self.display(nxt)
    return Public
