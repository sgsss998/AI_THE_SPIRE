"""Reject a stale or impossible drink, and preserve unrelated registered reward scenes."""
import gzip
import json
from ..following_combat.capture import legal,replay,step
from ..registered_joint_boundaries import edition as base
from silent_env.runtime import StaleFrameError
from .source import HERE,OLD,campaign
from . import candidate

def start(module,index):
    c=campaign.files.read(HERE/'cases'/f'{index:04}.json')
    arch=next((OLD/'cohort'/c['sig']).glob(f'*/routes/{index:04}.json.gz'))
    assert campaign.files.sha(arch)==c['route']
    with gzip.open(arch,'rt') as stream: row=json.load(stream)['row']
    return replay(module,c['job'],row['actions'][:c['step']])

def run():
    unaffected=[]
    for i in (4336,4461,8971):
        baseline=start(base,i); test=start(candidate,i)
        e,s,f=test
        old=baseline[2]
        assert f.state.vector==old.state.vector and f.supported_actions==old.supported_actions and f.action_gaps==old.action_gaps
        assert e._raw.packet_sha256==baseline[0]._raw.packet_sha256
        unaffected.append(dict(index=i,raw=e._raw.packet_sha256,gaps=f.action_gaps,legal=legal(f)))
    e,s,f=start(candidate,2177)
    assert f.supported_actions[70] and not f.supported_actions[71]
    after=step(s,f,70)
    pos=e._raw.packet_sha256
    assert after.state.vector[0]==f.state.vector[0]+5 and not after.supported_actions[70]
    try:
        step(s,f,70)
    except StaleFrameError:
        pass
    else:raise ValueError('Stale potion was consumed twice')
    assert pos==e._raw.packet_sha256
    campaign.files.write(HERE/'NEGATIVE.json',dict(signature=candidate.interface_signature().state_sha256,
          stale_rejected=True,empty_slot_disabled=True,unchanged=unaffected))
    print('Passed three unchanged scenes and stale consumption',flush=True)

if __name__=='__main__':run()
