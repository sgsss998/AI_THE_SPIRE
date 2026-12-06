"""Queue drinks taken during an existing card decision in verified original order."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ....bonfire_offerings import Session
from ....selection_inventory import belt
from ....shop_range.audit import POT,REL
from ....oracles.step_checks import mismatch
from ....ordinary_pairs.brew import session as brew
from ....ordinary_pairs.brew.session import START
from .. import edition as smoke

HERE=Path(__file__).resolve().parent
TAG='+queued-bottles-in-original-hand-screen-v1'
FILES=('edition.py','queue.cpp','geometry.py','gym_env.py','../../registered_dagger_roster/integration.py',
       '../../../death_family/thief_rewards/observation/build.py')

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:
        return belt.build(tmp,HERE/'queue.cpp','_r7_hand_selection_delayed_drinks')


def menu(e,f):
    v=f.state.vector;r=e._raw
    if (f.done or f.page not in ('DELEGATED','SETUP_HAND') or belt.GAP not in f.action_gaps or
            r is None or r is not e._source._current or e._source._env.steps!=f.engine_steps or r.engine_steps!=f.engine_steps
            or v[5:8]!=(20,9,1) or v[16]!=2 or v[16:22]!=r.raw_base[16:22]
            or r.packet_sha256!=r.choice_metadata['packet_sha256']):return None
    sel=r.choice_metadata['selection']
    if not sel['combat_select_active'] or sel['input_state']!=2:return None
    layout=e._inner.delegate._layout if f.page=='SETUP_HAND' else r.hand_order
    if layout is None or (f.page=='DELEGATED' and not layout.active):return None
    count=len(layout.remaining)+len(layout.selected);selected=len(layout.selected)
    if not 1<=count<=10 or sorted(layout.remaining+layout.selected)!=list(range(count)):return None
    slots={j:int(w) for j,w in enumerate(v[17:22]) if w}
    if not slots:return None
    family={POT.get(w) for w in slots.values()}
    if ('ENTROPIC_BREW' in family and len(slots)==2 and len(family)==2 and
            family-{'ENTROPIC_BREW'}<={'ESSENCE_OF_STEEL','FLEX_POTION','CULTIST_POTION','LIQUID_BRONZE','FAIRY_POTION'} and
            sel['task_name']=='DISCARD' and sel['pick_count']==1 and not sel['can_pick_zero'] and
            f.page=='DELEGATED' and not any(REL.get(w) in ('TOY_ORNITHOPTER','SACRED_BARK','SOZU') for w in v[32:112:2])):
        bs=next(j for j,w in slots.items() if POT[w]=='ENTROPIC_BREW')
        drops={105+j for j in slots}
        drinks={70+j for j,w in slots.items() if POT[w]!='FAIRY_POTION'}
        if {a for a in range(70,110) if f.supported_actions[a]}!=drops|drinks:return None
        before,rolled,final=brew.reader().plan(e._source._env,f.engine_steps,bs)
        if (list(rolled),tuple(final))!=brew.forecast(before,2):return None
        return {}
    if any(not f.supported_actions[105+j] or f.supported_actions[70+j] for j in slots):return None
    if {a for a in range(70,110) if f.supported_actions[a]}!={105+j for j in slots}:return None
    accepted={70+j:(j,wire,count,selected) for j,wire in slots.items() if reader().allowed(e._source._env,f.engine_steps,j,wire,count,selected)}
    return accepted if len(accepted)==len(slots) else None


class Public(Session):
    def __init__(self,delegate,engine):
        super().__init__(delegate,engine)
        self.tagged=False

    def project(self,f):
        self.add=menu(self.engine,f)
        if self.add is not None:
            rights=tuple(x or i in self.add for i,x in enumerate(f.supported_actions))
            gaps=tuple(g for g in f.action_gaps if g!=belt.GAP)
            f=replace(f,supported_actions=rights,action_gaps=gaps,policy_mask=None if gaps else rights)
        v=f.state.vector
        if self.tagged and not f.done and v[7]:
            out=list(v)
            for i,k in enumerate(reader().queue(self.engine._source._env),START):
                if k:
                    if out[i]:raise InterfaceMismatch('Overlapping deadlines in the hand-potion queue')
                    out[i]=k
            v=tuple(out)
        self.public=replace(f,state=replace(f.state,vector=v,state_version=f.state.state_version+TAG))
        return self.public

    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self.public.frame_id!=frame_id:raise StaleFrameError('Expired hand selection')
            return self.public.policy_mask

    def reset(self,*args,**kwargs):
        self.tagged=False
        return super().reset(*args,**kwargs)

    def reset_fixture(self,*args,**kwargs):
        self.tagged=False
        return super().reset_fixture(*args,**kwargs)

    def step(self,action,*,frame_id,action_version,**kw):
        with self._lock:
            if not self.add or isinstance(action,bool) or not isinstance(action,Integral) or action not in self.add:
                return super().step(action,frame_id=frame_id,action_version=action_version,**kw)
            old=self.public;e=self.engine
            if old.frame_id!=frame_id:raise StaleFrameError('Expired hand drink')
            if old.action_version!=action_version:raise InterfaceMismatch('Wrong hand drink coordinates')
            slot,wire,count,picked=self.add[action]
            if not reader().allowed(e._source._env,old.engine_steps,slot,wire,count,picked):
                raise InterfaceMismatch('Hand drink or physical slot changed')
            f=self.delegate.step(105+slot,frame_id=frame_id,action_version=action_version,**kw)
            if f.page!=old.page or f.engine_steps!=old.engine_steps+1 or f.state.vector[17+slot]:
                raise InterfaceMismatch('Consuming a hand bottle disturbed the selection')
            reader().settle(e._source._env,f.engine_steps,slot,wire,count,picked)
            self.tagged=True
            return self.project(f)


TOY_WIRES={k for k,n in POT.items() if n in {'DEXTERITY_POTION','STRENGTH_POTION','BLOCK_POTION','ENERGY_POTION','ANCIENT_POTION'}}
HEALS={1024+k for k in TOY_WIRES}

def clean(f):
    if not f.state.state_version.endswith(TAG):raise InterfaceMismatch('Expected queued hand-potion edition')
    v=f.state.vector
    if any(w in HEALS for w in v[START:START+50]):
        v=(*v[:START],*(0 if w in HEALS else w for w in v[START:START+50]),*v[START+50:])
    return replace(f,state=replace(f.state,vector=v,state_version=f.state.state_version.removesuffix(TAG)))

def check_frame(f,parent):
    issues=list(parent.checks.audit_frame(clean(f)))
    v=f.state.vector;q=v[START:START+50]
    for i,w in enumerate(q):
        if w in HEALS and (not v[7] or f.done or not any(REL.get(r)=='TOY_ORNITHOPTER' for r in v[32:112:2]) or
                i==0 or q[i-1]!=(w-1024)*6):
            issues.append(mismatch('pending_toy_heal','immediately after its originating potion',i))
    return issues

def check_transition(b,action,n,parent):
    v=b.state.vector;w=n.state.vector
    if 70<=action<75 and v[905]==2 and b.page in ('DELEGATED','SETUP_HAND'):
        slot=action-70;wire=int(v[17+slot])
        if POT.get(wire)=='GAMBLERS_BREW' and b.page=='DELEGATED':
            from experiments.hand_binding_v3.hand_binding import Candidate, STATE_VERSION, layout_from_candidate
            layout=layout_from_candidate(Candidate(STATE_VERSION,v[:3118]))
            if layout is not None and not layout.remaining and layout.selected:
                issues=list(parent.checks.audit_transition(clean(b),105+slot,clean(n)))
                if w[17+slot] or v[START:START+50]!=w[START:START+50] or b.page!=n.page:
                    issues.append(mismatch('gamblers_empty_hand','spent without new chooser',action))
                return issues
    issues=list(parent.checks.audit_transition(clean(b),action,clean(n)))
    if 70<=action<75 and v[905]==2 and b.page=='DELEGATED' and wire in TOY_WIRES and any(REL.get(r)=='TOY_ORNITHOPTER' for r in v[32:112:2]):
        changed=[now for before,now in zip(v[START:START+50],w[START:START+50]) if before!=now]
        if (w[17+slot] or b.page!=n.page or v[0]!=w[0] or v[900:902]!=w[900:902] or changed!=[6*wire,1024+wire]):
            issues.append(mismatch('toy_bottle_and_heal',[6*wire,1024+wire],changed))
    return issues

def wrap(parent):
    old=parent.interface_signature()
    if old.observation_dimension!=3657 or old.actions!=224 or TAG in old.state_version:raise InterfaceMismatch('Incompatible hand parent')
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        h=sha256()
        for name in FILES:
            h.update(name.encode());h.update(sha256((HERE/name).read_bytes()).digest())
        def pin(v):return sha256(v.encode()+h.digest()).hexdigest()
        return replace(old,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),
            state_version=old.state_version+TAG,action_source_sha256=pin(old.action_source_sha256),action_adapter_version=old.action_adapter_version+TAG)
    return SimpleNamespace(__name__=parent.__name__+'.queued_hand',__file__=__file__,parent_edition=parent,
        make_engine=parent.make_engine,make_session=make_session,interface_signature=signature,
        checks=SimpleNamespace(audit_frame=lambda f:check_frame(f,parent),
            audit_transition=lambda b,a,n:check_transition(b,a,n,parent)))

runtime=wrap(smoke)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
