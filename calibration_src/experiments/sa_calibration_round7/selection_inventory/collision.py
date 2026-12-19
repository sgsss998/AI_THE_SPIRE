"""Read official v39 observations on two independently prepared retail seed-15 states."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from . import belt, belt_candidate, verify_belt
from .. import city_inventory as v39
from ..campaign import write
from ..wall.verify import step,legal
HERE=Path(__file__).resolve().parent

def digest(values):
    return sha256(json.dumps(values,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def run():
    source=HERE.parents[2]/'native_runtime/compact_fixture_hand_potion193_seed15/hand_audit/commands.jsonl'
    seq=[json.loads(line)['aid'] for line in source.read_text().splitlines()][:60]
    assert seq[-1]==111
    forks={}
    with TemporaryDirectory() as temp:
        probe=belt.build(temp,HERE/'collision_fixture.cpp','_r7_seed15_fixture')
        for name,drink in [('drink',True),('discard',False)]:
            e=v39.make_engine();ss=v39.make_session(e);f=ss.reset(15)
            for aid in seq[:-1]:f=step(ss,f,aid)
            old_capture=e._source._capture;invocations=[]
            def fixture_then_original_capture():
                assert not invocations
                probe.fork(e._source._env,drink);invocations.append(name)
                return old_capture()
            e._source._capture=fixture_then_original_capture
            try:f=step(ss,f,111)
            finally:e._source._capture=old_capture
            assert invocations==[name] and len(f.state.vector)==3173 and len(f.supported_actions)==193 and f.policy_mask==f.supported_actions
            before=f
            after=step(ss,f,172)
            ee,updated,new=verify_belt.load(15,seq)
            new=step(updated,new,70 if drink else 105)
            assert before.state.vector==new.state.vector[:3173] and new.supported_actions==before.supported_actions
            assert updated.parent_frame.state.vector==before.state.vector
            assert new.policy_mask==before.policy_mask and len(new.state.vector)==3323
            final=step(updated,new,172);assert after.state.vector==final.state.vector[:3173]
            assert after.state.vector[994]==(8 if drink else 18)
            forks[name]=dict(old_state=before.state.vector,old_supported=before.supported_actions,old_complete=before.policy_mask,
                             added=new.state.vector[3173:],hp_after_confirm=int(after.state.vector[994]),
                             hashes=dict(v39_S3173=digest(before.state.vector),v39_supported_A193=digest(before.supported_actions),
                                         v39_complete_A193=digest(before.policy_mask),new_S3323=digest(new.state.vector)))
    assert forks['drink']['old_state']==forks['discard']['old_state']
    assert forks['drink']['old_supported']==forks['discard']['old_supported']
    assert forks['drink']['old_complete']==forks['discard']['old_complete']
    assert forks['drink']['added']!=forks['discard']['added']
    out=dict(seed=15,development_only=True,public_v39=v39.__name__,official_v39_state_signature=v39.interface_signature().state_sha256,
             driver='Only the missing original potion action is inserted at the observed physical boundary. No v39 observer, mask, or next Confirm implementation is changed.',
             real_original='NATIVE_EXPLOSIVE.json and experiments/hand_potion193/LIVE.json',v39_state_coordinates_compared=3173,
             v39_supported_mask_bits_compared=193,v39_complete_mask_bits_compared=193,original_actions=seq,branches=forks)
    write(HERE/'COLLISION_V39.json',out);print({key:v['hashes'] for key,v in forks.items()})
if __name__=='__main__':run()
