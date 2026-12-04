"""Audit a no-Courier game all the way to its original independent terminal."""
from pathlib import Path
import hashlib,json
from dataclasses import replace
from experiments.sa_calibration_round6.reference import write
from ....wall.verify import step,legal
from ....seven_runner import episode,geometry as old_geometry
from ...remaining_goods import current
from .candidate import wrap
from . import geometry,runner
HERE=Path(__file__).parent

def main():
    candidate=wrap(current);seed=123
    engine=candidate.make_engine();s=candidate.make_session(engine);f=s.reset(seed)
    e=current.make_engine();p=current.make_session(e);original=p.reset(seed)
    with old_geometry.using(current.interface_signature()):
        rr,_=episode.run(seed,'survival',2000,current,current.checks)
    h=hashlib.sha256();h2=hashlib.sha256()
    def compare(f,old):
        assert old.state.vector==f.state.vector[:-9] and old.supported_actions==f.supported_actions and old.policy_mask==f.policy_mask and old.action_gaps==f.action_gaps
        assert old.done==f.done and old.page==f.page
        for digest,data in [(h,old.state.vector),(h2,f.state.vector[:-9])]:digest.update(json.dumps(data,separators=(',',':')).encode())
    compare(f,original)
    for a in rr['actions']:
        f=step(s,f,a);original=step(p,original,a);compare(f,original)
    assert original.done and f.done and not s.process_record()['purchases']
    full=runner.trial(seed,'survival',2000,runtime=candidate)
    assert rr['actions']==full['actions'] and full['determinism']['matched'] and not full['semantic_counts']
    write(HERE/'BATCH.json',full)
    old_shape=old_geometry.describe(current.interface_signature());new_shape=geometry.describe(candidate.interface_signature())
    assert new_shape.extra_at==old_shape.extra_at and new_shape.width==old_shape.width+9
    write(HERE/'COMPATIBILITY.json',dict(seed=seed,reason=rr['reason'],actions=len(rr['actions']),frames=len(rr['actions'])+1,
          old_state_digest=h.hexdigest(),same_fields_after_extension=h2.hexdigest(),original_actions_mask_all_equal=True,full_new_run_repeated=True,
          geometry={'old':vars(old_shape),'new':vars(new_shape),'smoke_at':geometry.smoke_offset(new_shape)}))
if __name__=='__main__':main()
