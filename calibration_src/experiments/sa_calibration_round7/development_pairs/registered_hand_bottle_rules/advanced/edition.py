"""Additional independently tested card-changing, targeted and multi-effect drinks with Toy Ornithopter."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ....selection_inventory import belt
from ....shop_range.audit import POT,REL
from ....ordinary_pairs.brew.session import START
from ....oracles.step_checks import mismatch
from ..deferred import edition as parent

HERE=Path(__file__).resolve().parent
TAG='+toy-card-potion-choices-v1'
FILES=('edition.py','queue.cpp','geometry.py','gym_env.py','../deferred/edition.py',
       '../../registered_dagger_roster/integration.py','../../../death_family/thief_rewards/observation/build.py')
NAMES={'SNECKO_OIL','SPEED_POTION','GHOST_IN_A_JAR','BLESSING_OF_THE_FORGE','ATTACK_POTION','POWER_POTION','WEAK_POTION'}
WIRES={wire for wire,name in POT.items() if name in NAMES}
HEALS={1024+wire for wire in WIRES}

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'queue.cpp','_r7_toy_card_bottle')

def menu(e,f):
    v=f.state.vector;r=e._raw
    if (f.done or f.page!='DELEGATED' or belt.GAP not in f.action_gaps or r is None or r is not e._source._current or
            r.engine_steps!=f.engine_steps or e._source._env.steps!=f.engine_steps or r.packet_sha256!=r.choice_metadata['packet_sha256'] or
            v[5:8]!=(20,9,1) or v[16]!=2 or v[16:22]!=r.raw_base[16:22] or not r.hand_order.active):return None
    sel=r.choice_metadata['selection'];order=r.hand_order
    if not sel['combat_select_active'] or not sel['multi_task'] or sel['input_state']!=2 or sel['task_name']!='DISCARD':return None
    count=len(order.remaining)+len(order.selected);n=len(order.selected)
    if not 1<=count<=10 or sorted(order.remaining+order.selected)!=list(range(count)):return None
    slots={j:int(w) for j,w in enumerate(v[17:22]) if w}
    if not slots or not set(slots.values())<=WIRES or {a for a in range(70,110) if f.supported_actions[a]}!={105+j for j in slots}:return None
    added={}
    for j,wire in slots.items():
        target=0 if POT[wire]=='WEAK_POTION' else -1
        if target==0 and (v[993:1253]!=r.raw_base[993:1253] or not v[999] or any(v[1045:1253])):return None
        if not reader().allowed(e._source._env,f.engine_steps,j,wire,count,n,target):return None
        added[(75 if target==0 else 70)+j]=(j,wire,count,n,target)
    return added

class Public(parent.Public):
    project=bind(parent.Public.project,menu=menu,reader=reader,TAG=TAG)
    def step(self,action,*,frame_id,action_version,**kwargs):
        with self._lock:
            if not self.add or isinstance(action,bool) or not isinstance(action,Integral) or action not in self.add:
                return self.project(self.delegate.step(action,frame_id=frame_id,action_version=action_version,**kwargs))
            old=self.public;env=self.engine._source._env
            if old.frame_id!=frame_id:raise StaleFrameError('Expired toy drink')
            if old.action_version!=action_version:raise InterfaceMismatch('Wrong toy drink contract')
            args=self.add[action];slot=args[0]
            if not reader().allowed(env,old.engine_steps,*args):raise InterfaceMismatch('Changed toy drink')
            frame=self.delegate.step(105+slot,frame_id=frame_id,action_version=action_version,**kwargs)
            if frame.page!=old.page or frame.engine_steps!=old.engine_steps+1 or frame.state.vector[17+slot]:raise InterfaceMismatch('Lost card selection')
            reader().settle(env,frame.engine_steps,*args)
            self.tagged=True
            return self.project(frame)

clean=bind(parent.clean,TAG=TAG,HEALS=HEALS)
def frame(f,base):
    v=f.state.vector;issues=list(base.checks.audit_frame(clean(f)))
    for i,w in enumerate(v[START:START+50]):
        if w in HEALS and (not v[7] or f.done or not any(REL.get(x)=='TOY_ORNITHOPTER' for x in v[32:112:2])):
            issues.append(mismatch('toy_heal_outside_combat','combat with Toy Ornithopter',i))
    return issues

def transition(b,a,n,base):
    v=b.state.vector;w=n.state.vector
    out=list(base.checks.audit_transition(clean(b),a,clean(n)))
    if not(v[905]==2 and b.page=='DELEGATED' and 70<=a<100 and any(REL.get(r)=='TOY_ORNITHOPTER' for r in v[32:112:2])):return out
    slot=a-70 if a<75 else (a-75)%5;wire=int(v[17+slot])
    if wire not in WIRES:return out
    name=POT[wire];target=-1 if a<75 else (a-75)//5
    want=[wire*6+(target+1 if target>=0 else 0)]
    if name in ('SPEED_POTION','SNECKO_OIL'):want.append(wire*6+1)
    want.append(wire*6+1 if name=='BLESSING_OF_THE_FORGE' else 1024+wire)
    added=[y for x,y in zip(v[START:START+50],w[START:START+50]) if x!=y]
    if b.page!=n.page or v[0]!=w[0] or v[900:903]!=w[900:903] or w[17+slot] or added!=want:
        out.append(mismatch('toy_card_bottle_effect_order',want,added))
    return out

wrap=bind(parent.wrap,TAG=TAG,HERE=HERE,FILES=FILES,Public=Public,check_frame=frame,check_transition=transition)
runtime=wrap(parent)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
