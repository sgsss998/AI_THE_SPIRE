"""Check active original hooks, invalid inputs and stale inventory changes before any card acquisition."""
from dataclasses import replace
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from . import edition,session,source
from ...shop_range.audit import REL,POT
def run():
    _,e,s,f=source.position(3335,edition)
    v=f.state.vector
    held={n:k for k,n in REL.items()};bottles={n:k for k,n in POT.items()};rejected=[]
    for name in ('CERAMIC_FISH','MOLTEN_EGG','FROZEN_EGG','TOXIC_EGG','NLOTHS_GIFT'):
        w=list(v);w[32]=held[name]
        assert not session.eligible(w),name
        rejected.append(name)
    for name in ('FRUIT_JUICE','ENTROPIC_BREW'):
        w=list(v);w[17]=bottles[name]
        assert not session.eligible(w),name
        rejected.append(name)
    for slot in (17,32):
        w=list(v);w[slot]=100000
        assert not session.eligible(w)
        rejected.append('unidentified wire '+str(slot))
    f=source.city.step(s,f,110);assert f.page==session.PAGE
    before=(tuple(f.state.vector),tuple(session.current_deck(e)),e._source._env.steps)
    for a in (70,130,172,173):
        try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except (UnverifiedSemanticsError,ValueError,RuntimeError):pass
        else:raise AssertionError(a)
        assert (tuple(f.state.vector),tuple(session.current_deck(e)),e._source._env.steps)==before
        rejected.append('unavailable '+str(a))
    p=e._library_neutral_position
    start=list(p.start);start[1]^=1
    assert session.grid(e,p.page,start) is None
    old=e._current
    try:e.step(110,frame_id=old.frame_id,action_version='old-interface')
    except InterfaceMismatch:pass
    else:raise AssertionError('Unregistered action version')
    f=source.city.step(s,f,105)
    try:e.step(110,frame_id=old.frame_id,action_version=old.action_version)
    except StaleFrameError:pass
    else:raise AssertionError('Expired book grid')
    assert session.eligible(f.state.vector) and not f.supported_actions[105] and f.page==session.PAGE
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,
         rejected=rejected+['changed RNG source','wrong public version','pre-discard frame'],unchanged_after_denied=True))
if __name__=='__main__':run()
