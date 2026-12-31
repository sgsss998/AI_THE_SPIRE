"""Re-run the 116 registered inputs, then exercise the same end-turn action as the original game."""
from dataclasses import replace
from . import candidate,verify
from ..registered_remaining_deaths.capture import replay, snapshot, step, d
from .source import HERE
def run():
    case=d.read(HERE/'CASE_9111.json')
    evidence=[]
    for slot in range(5):
        e,s,f=replay(candidate,case['job'],case['actions'][:-2])
        path,doc=verify.original('1_end' if slot==1 else slot)
        links={};collected=[]
        for i,row in enumerate(doc['rows']):
            model=snapshot(e,f)
            try:
                verify.compare(row,model,links)
                consistent=True
            except AssertionError:
                if i!=3:raise
                consistent=False
            wanted=verify.rights(row)
            present=[j for j,b in enumerate(f.supported_actions) if b]
            collected.append(dict(stage=i,expected=wanted,actual=present,gaps=f.action_gaps,matched_physical=consistent,
                                  frame_checks=candidate.checks.audit_frame(f)))
            if i<3:assert present==wanted and consistent and not f.action_gaps and f.policy_mask==f.supported_actions
            if i==len(doc['rows'])-1:break
            a=(0,110+slot,170)[i]
            n=step(s,f,a);assert not candidate.checks.audit_transition(f,a,n);f=n
        evidence.append(dict(slot=slot,original=d.sha(path),compared=collected))
    d.write(HERE/'INTERFACE_CHECK.json',dict(signature=candidate.interface_signature().state_sha256,branches=evidence))
    print([(z['slot'],z['compared'][-1]['actual'],z['compared'][-1]['matched_physical']) for z in evidence])
if __name__=='__main__':run()
