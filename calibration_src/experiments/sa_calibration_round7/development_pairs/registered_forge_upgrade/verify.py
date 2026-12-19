"""Exercise every physical option, stale input protection, and the outcome of duplicate and final deck slots."""
from . import edition,source
from ..registered_paid_removals import source as registered
from ..following_combat.capture import legal,step
from ... import campaign
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

def run():
    ref=campaign.read(source.HERE/'ORIGINAL_1.json')
    e,s,f=registered.opening(source.INDEX,edition)
    assert legal(f)==[110,111,112] and len(ref['rows'][0]['options'])==3
    f=step(s,f,110)
    physical=ref['rows'][1]['shown']
    assert len(physical)==len(set(physical))==27
    origin=f
    slots=[]
    for a,position in zip(range(110,137),physical,strict=True):
        assert legal(f)==list(range(110,137))
        preview=step(s,f,a)
        states=preview.state.vector
        assert set(legal(preview))=={172,173} and states[2684+a-110]==203+position and states[325+6*(a-110)]==1
        f=step(s,preview,173)
        assert f.state.vector==origin.state.vector and f.frame_id!=origin.frame_id
        slots.append(position)
    rejected=[]
    for action,frame,error in [(172,f,UnverifiedSemanticsError),(173,f,UnverifiedSemanticsError),(137,f,UnverifiedSemanticsError),(110,origin,StaleFrameError)]:
        try:s.step(action,frame_id=frame.frame_id,action_version=frame.action_version)
        except error:rejected.append(action)
        else:raise AssertionError(('unexpectedly accepted',action))
    groups=campaign.read(source.HERE/'PAIRED.json')['groups']
    assert [g['physical'] for g in groups]==[2,26,29] and all(g['matched_frames']==6 for g in groups)
    result=dict(signature=edition.interface_signature().state_sha256,original_deck_size=30,
                original_positions=slots,previews_undone=len(slots),rejected=rejected,original_branch_frames=18)
    campaign.write(source.HERE/'VERIFIED.json',result)
    print(len(slots),rejected,flush=True)
if __name__=='__main__':run()
