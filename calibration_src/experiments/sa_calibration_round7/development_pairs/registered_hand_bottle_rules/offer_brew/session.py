"""Keep the three original colorless cards displayed while Entropic Brew and its two grants resolve."""
from dataclasses import replace
from numbers import Integral
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ....nested_offers import session as offers
from ....ordinary_pairs.brew import session as brew
from ....bonfire_offerings import Session

TAG='+entropic-on-colorless-offer-v1'

def active(e,f):
    current=getattr(e,'_colorless_brew_offer',None)
    return current if current and current.raw is e._raw and f and offers.available(e,f,'COLORLESS')==current.faces else None

project_cards=bind(offers.project,active=active)
attach=bind(offers.attach,active=active)

def install(e):
    previous=e.step
    e._colorless_brew_offer=None
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;raw=e._raw;env=e._source._env;m=active(e,f)
            proxy=getattr(e,'_colorless_brew_input',None)
            if proxy:
                if (not m or not m.verified or m.stage!='available' or proxy[0] is not raw or a!=110
                        or f.frame_id!=frame_id or f.action_version!=action_version):raise StaleFrameError('Expired colorless potion offer')
                op=proxy[1];drink=70<=op<75;slot=op-(70 if drink else 105)
                if slot not in m.slots or raw.raw_base[17+slot]!=brew.effects.BREW:raise InterfaceMismatch('Brew slot changed')
                initial,wires,final=brew.reader().plan(env,raw.engine_steps,slot)
                if (list(wires),tuple(final))!=brew.forecast(initial,int(raw.raw_base[16])):raise InterfaceMismatch('Different potion rolls')
                cards=offers.effects.extension().cards(env);card_rng=offers.effects.extension().rng(env)
                offers.belt.kernel().apply(env,raw.engine_steps,int(raw.raw_base[26]),slot,brew.effects.BREW,False)
                if drink:brew.reader().enqueue(env,env.steps,slot,wires,initial)
                fresh,out=e._refresh(raw,50+5*slot if drink else 75+slot)
                want=list(raw.raw_base);want[17+slot]=0
                if (fresh.raw_base!=tuple(want) or offers.effects.extension().cards(env)!=cards or offers.effects.extension().rng(env)!=card_rng or
                        offers.available(e,out,'COLORLESS')!=m.faces or tuple(brew.reader().stream(env))!=tuple(final if drink else initial)):
                    raise InterfaceMismatch('Bottle input changed reward cards, piles, actors, or random stream')
                e._colorless_brew_offer=offers.Offer(fresh,'COLORLESS','queued' if drink else 'discarded',(),m.faces,
                    m.enemies,m.rng,True,m.shown_corpses)
                return out
            out=previous(a,frame_id=frame_id,action_version=action_version)
            if m:
                if a in (110,111,112):e._colorless_brew_offer=None
                return out
            if not f or a not in (70,71) or offers.POT.get(f.state.vector[17+a-70])!='COLORLESS_POTION':return out
            if not offers.potion_offer(f,a,out,e._raw,e._source._backend):return out
            v=out.state.vector
            slots=tuple(i for i,w in enumerate(v[17:22]) if w)
            if (v[16]!=2 or [offers.REL.get(x) for x in v[32:112:2] if x]!=['RING_OF_THE_SNAKE'] or len(slots)!=1
                    or v[17+slots[0]]!=brew.effects.BREW or len(offers.effects.extension().cards(env)[0])>=10):return out
            faces=offers.available(e,out,'COLORLESS')
            if faces:
                e._colorless_brew_offer=offers.Offer(e._raw,'COLORLESS','available',slots,faces,e._raw.raw_base[993:1253],tuple(offers.effects.extension().rng(env)))
            return out
    e.step=advance

class Public(Session):
    def __init__(self,owner,e):
        install(e)
        super().__init__(attach(owner,e),e)
    def project(self,frame):
        f=project_cards(frame,self.engine)
        m=active(self.engine,f)
        if m and m.stage=='queued':
            vector=list(f.state.vector)
            for i,w in enumerate(brew.reader().queue(self.engine._source._env),brew.START):
                if w:
                    if w not in brew.KNOWN_WIRES or vector[i]:raise InterfaceMismatch('Overlapping original potion grants')
                    vector[i]=brew.GRANT+w
            f=replace(f,state=replace(f.state,vector=tuple(vector)))
        self.public=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired colorless card offer')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            f=self.public;m=active(self.engine,f)
            if (not m or m.stage!='available' or isinstance(a,bool) or not isinstance(a,Integral)
                    or a not in {base+j for base in (70,105) for j in m.slots}):
                return super().step(a,frame_id=frame_id,action_version=action_version,**kw)
            if frame_id!=f.frame_id:raise StaleFrameError('Expired colorless offer')
            if action_version!=f.action_version or not f.supported_actions[a]:raise UnverifiedSemanticsError('Unavailable offer bottle')
            self.engine._colorless_brew_input=(m.raw,a)
            try:return super().step(110,frame_id=frame_id,action_version=action_version,**kw)
            finally:self.engine._colorless_brew_input=None
