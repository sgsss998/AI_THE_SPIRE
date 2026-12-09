"""Step through each actual chest branch and replay the original development strategy to its natural end."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..bowl_doll_followups import paired
from ..discovery_after_casualty import natural
from ..following_combat.capture import replay,step,legal
from ...background_native.offscreen_probe import RETAIL
from . import edition,chest_rule,chest_original
from .source import HERE,campaign

def run():
    case=campaign.read(HERE/'CASE_493.json');job=case['job'];checks=[]
    for label,plan in chest_original.PLANS.items():
        evidence=HERE/f'CHEST_{label}.json';original=campaign.read(evidence)
        assert original['source']==RETAIL and original['original_plan']==plan and not original['errors']
        e,s,f=replay(edition,job,case['actions'])
        states=[]
        for j,row in enumerate(original['rows']):
            state=paired.model(e,f);actual=paired.retail(row)
            paired.compare(state,actual)
            a=None
            if j<len(plan):
                cmd=row['cmd'].split()
                a=171 if cmd==['proceed'] else state['controls'][int(cmd[1])]
                assert a in legal(f)
                old=f;f=step(s,f,a)
                assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,a,f)
            states.append(dict(original_command=row.get('cmd'),public_action=a,original=actual))
        checks.append(dict(branch=label,original_sha256=campaign.sha(evidence),steps=len(plan),frames=states))
    e,s,before=replay(edition,job,case['actions'][:-1])
    def physical(frame,vector):
        return replace(frame,state=replace(frame.state,vector=tuple(vector)))
    start=physical(before,e._raw.raw_base)
    after=step(s,before,case['actions'][-1])
    finish=physical(after,e._raw.raw_base)
    assert chest_rule.last_charge(start,finish)
    counter=next(n+1 for n in range(32,112,2) if start.state.vector[n]==chest_rule.chests.DOLL)
    for n in (0,2,3,6,14,23,counter):
        wrong=list(finish.state.vector);wrong[n]+=1
        assert not chest_rule.last_charge(start,physical(finish,wrong))
    sample=case['actions']
    result=bind(natural.one,edition=edition)(dict(job=job,prefix=sample))
    assert result['unchanged_prefix'] and result['decisions']>len(sample)
    campaign.write(HERE/'CHEST_CHECK.json',dict(signature=edition.interface_signature().state_sha256,original_source=RETAIL,original_branches=checks,
        natural=result,corrupt_openings_rejected=7,original_frames=sum(len(b['frames']) for b in checks),commands=sum(b['steps'] for b in checks)))
    print(result,flush=True)
if __name__=='__main__':run()
