"""Confirm that stale, out-of-range and unavailable public controls leave the underlying deck and RNG intact."""
from . import source,combined
from ..following_combat.capture import replay,step
from ..registered_wheel_removal.source import current
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

def trial(i):
    c=source.files.read(source.HERE/f'CASE_{i}.json');e,s,f=replay(combined,c['job'],c['prefix'])
    if i in (6199,9627):
        assert f.page=='PERMANENT_CARD_SHRINE_INTRO';f=step(s,f,110);f=step(s,f,110)
    raw=e._raw;notes=[]
    def unchanged():
        return (e._raw.packet_sha256,e._source._env.steps,current(e,f)['rng'],current(e,f)['master'])
    saved=unchanged()
    def reject(a,frame_id,version,kind):
        try:s.step(a,frame_id=frame_id,action_version=version)
        except (ValueError,InterfaceMismatch,StaleFrameError,UnverifiedSemanticsError) as exc:
            assert e._raw is raw and unchanged()==saved
            notes.append(dict(kind=kind,action=a,error=type(exc).__name__))
        else:raise AssertionError((i,kind,a))
    for key in (70,172,173,171):
        assert not f.supported_actions[key];reject(key,f.frame_id,f.action_version,'absent')
    selectable=[j for j,b in enumerate(f.supported_actions) if b and 110<=j<170]
    assert selectable;reject(selectable[-1]+1,f.frame_id,f.action_version,'past-last')
    reject(selectable[0],'outdated-original-frame',f.action_version,'stale')
    reject(selectable[0],f.frame_id,'different-action-version','version')
    return dict(index=i,page=f.page,actions=notes)
def run():
    results=[trial(i) for i in (6831,8288,6199,9627,4760,9734,9980,2687,7054)]
    source.files.write(source.HERE/'NEGATIVES.json',dict(signature=combined.interface_signature().state_sha256,rows=results,count=sum(len(r['actions']) for r in results)))
    print(len(results),sum(len(r['actions']) for r in results),flush=True)
if __name__=='__main__':run()
