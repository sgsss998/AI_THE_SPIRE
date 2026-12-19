from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...opening_inventory import version
from . import session

TAG='+r7-queued-entropic-brew-v1'

def without_grants(frame):
    v=list(frame.state.vector)
    for i in range(session.START,session.START+50):
        if session.GRANT<v[i]<=session.GRANT+max(session.KNOWN_WIRES):
            v[i]=0
    return replace(frame,state=replace(frame.state,vector=tuple(v)))

def checks_for(parent):
    def check_frame(f):
        issues=parent.audit_frame(without_grants(f))
        for i,n in enumerate(f.state.vector[session.START:session.START+50]):
            if n>=session.GRANT and (n-session.GRANT not in session.KNOWN_WIRES or not f.state.vector[7] or f.done):
                issues.append(dict(kind='invalid_pending_potion_grant',expected='combat potion identity',actual=[i,n]))
        return issues
    def check_transition(f,a,n):
        issues=parent.audit_transition(without_grants(f),a,without_grants(n))
        v,w=f.state.vector,n.state.vector
        if f.page not in ('DELEGATED','SETUP_HAND') or v[905]!=2 or not 70<=a<75 or v[17+a-70]!=session.effects.BREW:
            return issues
        items=[y-session.GRANT for x,y in zip(v[session.START:session.START+50],w[session.START:session.START+50]) if x!=y]
        if (len(items)!=int(v[16]) or any(k not in session.KNOWN_WIRES for k in items) or
                w[17+a-70]!=0 or v[26:29]!=w[26:29] or v[1253:1313]!=w[1253:1313] or v[898:903]!=w[898:903]):
            issues.append(dict(kind='entropic_hand_timing',expected='one deferred grant per slot and retained hand',actual=items))
        return issues
    return SimpleNamespace(audit_frame=check_frame,audit_transition=check_transition)

class Tagged(session.Session):
    def project(self,frame):
        f=super().project(frame)
        self.public=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        return self.public

def wrap(parent):
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Tagged(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,('ordinary_pairs/brew/candidate.py',
                         'ordinary_pairs/brew/session.py','ordinary_pairs/brew/grants.cpp'))
    return SimpleNamespace(__name__=parent.__name__+'.held_brew',make_engine=parent.make_engine,
                           make_session=make_session,interface_signature=signature,checks=checks_for(parent.checks))
