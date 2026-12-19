"""Compare the seeded original retry against the public model while preserving its historical label."""
from types import SimpleNamespace
import gzip,json
from ..registered_wing_and_split import run as joint
from .run import HERE,old

def compare(attempt):
    folder=HERE/'runs'/attempt
    start=old.collect.json.loads((folder/'START_INPUT.json').read_bytes())
    assert start['development_archive']=='random31' and old.collect.json.loads((folder/'AUTOSAVE_SEED.json').read_bytes())['seed_set']
    p=joint.paired
    compare=p.compare.suite(joint.edition,HERE,(p.wheel,p.forethought,p.bottle,p.elapsed,p.powers.wrap,joint.controls.wrap)).run.__globals__['compare']
    build=compare.__globals__['build']
    def retry_checks(special):
        assert not special
        checks=build(False)
        def adjudicate(target,name,registered_historical):
            assert target==folder and name==joint.edition.__name__ and not registered_historical
            return checks.adjudicate(target,name,True)
        return SimpleNamespace(adjudicate=adjudicate)
    result=old.bind(compare,build=retry_checks)(folder,31)
    assert result['development_replay'] and result['original_inputs']==json.loads((folder/'RESULT.json').read_bytes())['actions']
    trace=HERE/'REPLAY31.json.gz'
    trace.write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
    summary={k:result[k] for k in ('seed','original_inputs','checked_original_inputs','first_problem','terminal_pairs',
                                   'last_decision_pair','field_group_checks','passing_in_measured_scope')}
    summary.update(version=joint.edition.interface_signature().state_sha256,full_sha256=old.digest(trace),seeded_retry=True)
    (HERE/'COMPARISON31.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary['checked_original_inputs'],summary['first_problem'],flush=True)

if __name__=='__main__':
    import sys
    compare(sys.argv[1])
