"""Write the release manifest and exercise the official width-aware campaign entry point."""
from dataclasses import asdict
from hashlib import sha256
from . import runtime,kernel
from ...seven_runner import campaign,geometry
from ...campaign import write
def run():
    h=kernel.HERE;sig=runtime.interface_signature()
    with geometry.using(sig):
        record=campaign.trial(569593809639991074,'explore',cap=2000,runtime=runtime,verify_repeat=True)
    assert record['reason']=='loss' and not record['exception'] and not record['semantic_counts'] and record['determinism']['matched']
    write(h/'RUNNER_PILOT.json',record)
    sources=['smoke.cpp','session.py','candidate.py','kernel.py','audit.py','native.py','schema.json','ORIGINAL_CLOCK.json','RetailEscapeClock.java','runtime.py']
    evidence=['ORIGINAL_CLOCK_WITH_NATIVE.json','TIMED_PAIRED.json','PAIRED.json','SMOKE_8.json','ALL_466.json','RUNNER_PILOT.json']
    digest=lambda name:sha256((h/name).read_bytes()).hexdigest()
    write(h/'MODULE.json',dict(signature=asdict(sig),source_hashes={n:digest(n) for n in sources},evidence_hashes={n:digest(n) for n in evidence},
                               base=runtime.sixth.__name__,seven_parent_signature=runtime.parent.interface_signature().state_sha256))
    print(sig.state_sha256,sig.observation_dimension,sig.actions)
if __name__=='__main__':run()
