"""Exercise the model's actual frame/transition validators throughout the recorded double-boss ending."""
from ..three_key_endgame import compare
from . import edition,campaign

def run():
    src=campaign.files.read(compare.EXISTING/'twin-first.json');record=campaign.files.read(compare.HERE/'TWINS_POSITION.json')
    n=record['position']['prefix'];e,s,f=compare.sim.at(edition,src['seed'],src['actions'][:n])
    issues=[];states=0;actions=0
    for i,r in enumerate(record['rows']):
        states+=1;issues.extend(dict(index=i,when='frame',detail=p) for p in edition.checks.audit_frame(f))
        aid=r['action']
        if aid is not None:
            actions+=1;g=compare.sim.step(s,f,aid)
            issues.extend(dict(index=i,when='transition',detail=p) for p in edition.checks.audit_transition(f,aid,g));f=g
    report=dict(signature=edition.interface_signature().state_sha256,actions=actions,states=states,done=f.done,terminal_panache=f.state.vector[3445],issues=issues)
    campaign.files.write(campaign.HERE/'DEEP_AUDIT.json',report)
    assert (states,actions,f.done,f.state.vector[3445],issues)==(21,20,True,5,[])
    print(states,actions,report['terminal_panache'])
if __name__=='__main__':run()
