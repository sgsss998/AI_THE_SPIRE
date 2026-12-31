"""Measure the simulator's queued power transition on both sides of a genuine lethal Twin Slam."""
from functools import lru_cache
from tempfile import TemporaryDirectory
import gzip
import json
from ..registered_chests_and_transforms import edition
from ..following_combat.capture import step, legal
from ...death_family.thief_rewards.observation.build import build
from .original import HERE, campaign

@lru_cache
def reader():
    with TemporaryDirectory() as temp:
        return build(temp, HERE/'State.cpp', '_r7_guardian_terminal_witness')


def branches(runtime):
    path = HERE.parent/'registered_chests_and_transforms/originals/14.json.gz'
    with gzip.open(path,'rt') as stream:
        pair = json.load(stream)
    assert len(pair['rows']) == 307 and pair['rows'][-1]['public_action'] == 170
    result = []
    for delta in (0,4):
        engine = runtime.make_engine()
        session = runtime.make_session(engine)
        frame = session.reset(pair['seed'])
        for row in pair['rows'][:-1]:
            if row['public_action'] is not None:
                frame = step(session, frame, row['public_action'])
        env = engine._source._env
        before = reader().read(env)
        assert before['hp']==3 and before['block']==6 and before['enemy_hp']==53 and legal(frame)==[170]
        if delta:
            reader().add_control_hp(env)
        after = step(session,frame,170)
        result.append(dict(delta=delta, before=before, after=reader().read(env), done=after.done,
                           initial_monster=frame.state.vector[993:1045], final_monster=after.state.vector[993:1045],
                           legal=legal(after), observed_hp=after.state.vector[0]))
    return dict(signature=runtime.interface_signature().state_sha256,replay=campaign.files.sha(path),
                journal=pair['journal_sha256'],branches=result)

if __name__=='__main__':
    result=branches(edition)
    campaign.files.write(HERE/'MODEL.json',result)
    print([(r['delta'],r['after']) for r in result['branches']],flush=True)
