from copy import deepcopy
from . import paired,original,edition
from ..following_combat.capture import replay,step,legal
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

def run():
    sample=original.campaign.read(original.SOURCE);r=original.campaign.read(original.HERE/'RETAIL_4.json')['rows']
    route=sample['actions'];e,s,f=replay(edition,sample['job'],route[:-3]);tokens=paired.bindings(e,f,r[0])
    for a in route[-3:]:f=step(s,f,a)
    assert legal(f)==list(range(110,116));raw=e._raw
    blocked=[]
    for name,action,frame,version in [('past_end',116,f.frame_id,f.action_version),('end',170,f.frame_id,f.action_version),
        ('pass',177,f.frame_id,f.action_version),('drop_empty',105,f.frame_id,f.action_version),
        ('stale',114,'not-the-published-frame',f.action_version),('wrong_version',114,f.frame_id,'wrong-version')]:
        try:s.step(action,frame_id=frame,action_version=version)
        except (StaleFrameError,InterfaceMismatch,UnverifiedSemanticsError) as err:blocked.append((name,type(err).__name__))
        else:raise AssertionError(name)
        assert e._raw is raw
    next_f=step(s,f,114);paired.check(e,next_f,r[4],tokens)
    wrong=[]
    for error in ['wrong_strike','paid_cost','missing_corpse','spore_again','discard_reorder']:
        altered=deepcopy(r[4])
        if error=='wrong_strike':
            altered['hand'][-1][1],altered['discard'][3][1]=altered['discard'][3][1],altered['hand'][-1][1]
        elif error=='paid_cost':altered['hand'][-1][2]=1
        elif error=='missing_corpse':altered['enemies'][2]['is_gone']=False
        elif error=='spore_again':altered['powers'][0]['amount']+=2
        else:altered['discard'][0],altered['discard'][1]=altered['discard'][1],altered['discard'][0]
        try:paired.check(e,next_f,altered,tokens)
        except AssertionError:wrong.append(error)
        else:raise AssertionError('Failed to detect '+error)
    original.campaign.write(original.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,
        rejected_commands=blocked,rejected_corrupt_states=wrong))
if __name__=='__main__':run()
