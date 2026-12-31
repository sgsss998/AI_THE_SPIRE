"""Corrupt individual Big Fish receipts and verify the unchanged validator rejects them."""
from unittest.mock import patch
from . import capture,edition,belt

def run():
    results=[]
    for i in (3494,3839):
        case=capture.campaign.read(capture.HERE/f'CASE_{i}.json')
        e,s,f=capture.capture.replay(edition,case['job'],case['actions'][:-1])
        pairs=[]
        validate=belt.settled
        def observe(old,new):
            result=validate(old,new);pairs.append((old,new));return result
        with patch.object(belt,'settled',observe):
            after=capture.capture.step(s,f,case['actions'][-1])
        assert len(pairs)==1 and capture.capture.legal(after)==[110]
        old,new=pairs[0];assert validate(old,new) is not None
        damaged={'one fewer slot':(16,3),'missing curse':(22,int(old[22])),
                 'wrong gold':(2,int(new[2])+1),'other new relic':(32+2*int(old[23]),belt.box.DOLL),
                 'wrong physical curse':(706+2*int(old[22]),int(old[706]))}
        for label,(at,value) in damaged.items():
            changed=list(new);changed[at]=value
            assert validate(old,tuple(changed)) is None,label
            results.append([i,label])
    capture.campaign.write(capture.HERE/'NEGATIVE.json',dict(edition=edition.interface_signature().state_sha256,rejected=results))
    print(len(results),flush=True)
if __name__=='__main__':run()
