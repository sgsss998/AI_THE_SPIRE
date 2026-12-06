"""Recheck all affected development prefixes in the combined public session and its independent auditor."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from . import examples,candidate,held
from experiments.sa_calibration_round6.reference import read,write
from ...grids.verify import step
from ..verify import keys
from ...selection_inventory import belt
from ...selection_inventory.session import REPLACEMENT
def replay(job):
    r=examples.source(job['seed']);e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
    seen=[];wanted={c['step']:c for c in job['cases']};checks=candidate.checks
    for j,a in enumerate([*r['actions'],None]):
        if j in wanted:
            seen.append(dict(step=j,old_gaps=wanted[j]['gaps'],after=f.action_gaps,extra=sorted(set(keys(f))-set(wanted[j]['legal']))))
            assert not checks.audit_frame(f),(j,checks.audit_frame(f))
        if a is None:break
        if not f.supported_actions[a]:
            ee,ss,orig=examples.at(r['seed'],j)
            assert not orig.supported_actions[a],(r['seed'],j,a,keys(f),keys(orig),f.action_gaps,orig.action_gaps)
            assert max(wanted)<=j
            return dict(seed=r['seed'],source=len(r['actions']),checks=seen,old_unsupported=dict(index=j,action=a,old_legal=keys(orig),new_legal=keys(f)))
        before=f;f=step(s,f,a)
        if j in wanted:assert not checks.audit_transition(before,a,f),(j,checks.audit_transition(before,a,f))
    return dict(seed=r['seed'],source=len(r['actions']),checks=seen)
def main():
    cases=[r for p in sorted(examples.HERE.glob('shard-*.json')) for r in read(p)['rows'] if r['cases']]
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(replay,cases))
    failures=[(r['seed'],case['step'],case['after']) for r in rows for case in r['checks'] if case['after']]
    sig=candidate.interface_signature()
    write(examples.HERE/'AUDITED.json',dict(signature=sig.state_sha256,observation=sig.observation_dimension,actions=sig.actions,
        records=rows,total=sum(len(r['checks']) for r in rows),residual=failures))
if __name__=='__main__':main()
