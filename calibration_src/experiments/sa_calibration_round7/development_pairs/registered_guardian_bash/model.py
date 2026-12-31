"""Replay the recorded game, varying only health across the final Fierce Bash."""
from functools import lru_cache
from tempfile import TemporaryDirectory
from ..registered_guardian_terminal import model as twin
from ..registered_rewards_and_guardian import edition
from ..registered_looter_terminal.audit import read_packed
from .original import HERE, prior

@lru_cache
def witness():
    with TemporaryDirectory() as temp:
        return twin.build(temp, HERE/'Bash.cpp', '_r7_guardian_bash_control')

def physical(env):
    state = twin.reader().read(env)
    vulnerable = witness().vulnerable(env)
    if vulnerable:
        state['powers']['Vulnerable'] = vulnerable
    return state

def run():
    path = HERE.parent/'registered_rewards_and_guardian/originals/15.json.gz'
    pair = read_packed(path)
    assert len(pair['rows']) == pair['checked_original_inputs'] == 258
    assert pair['rows'][-1]['public_action'] == 170
    rows = []
    for delta in (0, 4):
        engine = edition.make_engine()
        session = edition.make_session(engine)
        frame = session.reset(pair['seed'])
        for record in pair['rows'][:-1]:
            if record['public_action'] is not None:
                frame = twin.step(session, frame, record['public_action'])
        env = engine._source._env
        before = physical(env)
        assert frame.supported_actions[170]
        if delta:
            witness().survive(env)
        result = twin.step(session, frame, 170)
        rows.append(dict(delta=delta, before=before, after=physical(env), done=result.done,
                         initial_monster=frame.state.vector[993:1045], final_monster=result.state.vector[993:1045],
                         legal=twin.legal(result), observed_hp=result.state.vector[0]))
    prior.campaign.files.write(HERE/'MODEL.json', dict(signature=edition.interface_signature().state_sha256,
        replay=prior.campaign.files.sha(path), journal=pair['journal_sha256'], branches=rows))
    print([(row['delta'],row['after']) for row in rows],flush=True)

if __name__=='__main__':
    run()
