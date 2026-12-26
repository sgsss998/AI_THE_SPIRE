from dataclasses import replace
import json
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from . import verify,candidate,session
from ...grids.verify import step
def run():
    cases=[]
    for seed in verify.CASES:
        e,s,f=verify.start(seed,candidate)
        slot=next(j for j,w in enumerate(f.state.vector[17:22]) if w)
        empty=1-slot
        tests=[('wrong_belt_slot',105+empty),('wrong_target',75+slot),('invalid_card',125),('boolean',True)]
        if seed==8000016:tests.append(('fairy_cannot_drink',70+slot))
        assert not candidate.checks.audit_frame(f)
        rejects=[];r=e._raw;h,p=session.single.objects(e._source._env)
        for label,action in tests:
            try:step(s,f,action)
            except (ValueError,UnverifiedSemanticsError,InterfaceMismatch):pass
            else:raise AssertionError(label)
            assert e._raw is r and session.single.objects(e._source._env)==(h,p)
            rejects.append(label)
        counts=session.kernel().pending_counts(e._source._env,r.engine_steps)
        inner=e._current
        for label,index,override in [('other_relic',32,session.single.BARK),('other_inventory',17+slot,0)]:
            values=list(inner.state.vector);values[index]=override
            assert session.controls(e,replace(inner,state=replace(inner.state,vector=tuple(values)))) is None,label
        moved=step(s,f,105+slot)
        try:step(s,f,105+slot)
        except (StaleFrameError,UnverifiedSemanticsError,InterfaceMismatch):pass
        else:raise AssertionError('Double consumption')
        assert e._source._env.steps==r.engine_steps+1 and not moved.state.vector[17+slot]
        assert not candidate.checks.audit_frame(moved) and not candidate.checks.audit_transition(f,105+slot,moved)
        card=step(s,moved,110)
        assert not candidate.checks.audit_frame(card)
        cases.append(dict(seed=seed,pending_counts=counts,rejected=rejects+['other_relic','other_inventory','stale_double_consume']))
    (verify.HERE/'NEGATIVES.json').write_text(json.dumps(cases,indent=2)+'\n')
    print('negative cases',len(cases),cases)
if __name__=='__main__':run()
