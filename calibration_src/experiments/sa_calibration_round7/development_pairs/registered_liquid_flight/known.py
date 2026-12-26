"""Check the actual signed menu, gameplay costs and unique returned Strike for fast and delayed input."""
from . import edition
from ..registered_liquid_return_family import source
from ..registered_hand_bottle_rules.bark import souls
from ..following_combat.capture import replay,step
from silent_env.runtime import StaleFrameError

def sequence(pos,mode):
    case=source.files.read(source.HERE/'CASE_1301.json')
    job,old=source.original.registration(source.original.FOLDER/'1301.json.gz')
    e,s,f=replay(edition,job,old['actions'][:-2]);observations=[]
    def act(a):
        nonlocal f
        before=f
        f=step(s,f,a)
        assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(before,a,f)
    def sample():return dict(legal=[i for i,v in enumerate(f.supported_actions) if v],encoded=souls.decode(f.state.vector),cost=[r[4] for r in source.snapshot(e,f)['piles'][0]],gaps=f.action_gaps)
    observations.append(sample())
    assert f.pending==(2,) and f.supported_actions[souls.WAIT]
    if mode=='early':
        oldf=f;act(souls.WAIT)
        try:s.step(70,frame_id=oldf.frame_id,action_version=oldf.action_version)
        except StaleFrameError:pass
        else:raise AssertionError('Wait did not invalidate previous public frame')
    act(70);observations.append(sample())
    if mode=='grid':act(souls.WAIT);observations.append(sample())
    act(110+pos);observations.append(sample())
    uuid=source.snapshot(e,f)['piles'][0][-1][1];cost=observations[-1]['cost'][-1]
    assert uuid=={3:3,4:2}[pos] and cost==int(pos==4 and mode=='fast'),(pos,mode,observations)
    expected=[170] if cost else [12,22,32,170]
    assert observations[-1]['legal']==expected and not observations[-1]['gaps']
    return dict(position=pos,mode=mode,object=uuid,cost=cost,states=observations)
if __name__=='__main__':
    from pathlib import Path
    result=[sequence(p,m) for p,m in [(4,'fast'),(3,'fast'),(4,'early'),(4,'grid')]]
    source.files.write(Path(__file__).with_name('COUNTEREXAMPLE.json'),dict(sha=edition.interface_signature().state_sha256,results=result))
    print([(r['position'],r['mode'],r['cost']) for r in result])
