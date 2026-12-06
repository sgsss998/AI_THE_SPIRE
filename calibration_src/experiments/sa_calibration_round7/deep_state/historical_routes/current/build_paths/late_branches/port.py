"""Re-enter a selected historical line from Neow on a named build and reproduce every public input."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib import import_module
from pathlib import Path

from ...first import HERE, read, write
from .....natural.run import fingerprint
from .....endgame_search.tournament import step

HERE_OUT = Path(__file__).resolve().parent
DEFAULT = 'experiments.sa_calibration_round7.panache_relics_and_encounters'


def public(frame):
    vector = frame.state.vector
    return dict(page=frame.page, floor=int(vector[3]), screen=int(vector[6]),
                hp=int(vector[0]), maximum_hp=int(vector[1]), keys=list(vector[12:15]),
                done=frame.done, gaps=list(frame.action_gaps),
                actors=[list(vector[j:j+4]) for j in (993,1045,1097)],
                legal=[i for i,b in enumerate(frame.supported_actions) if b])


def port(source, name, build=DEFAULT, stop=None):
    model = import_module(build)
    record = read(HERE/'build_paths'/source)
    seed = record['seed']
    engine = model.make_engine()
    owner = model.make_session(engine)
    frame = owner.reset(seed, ascension=20, final_act=True)
    moves = []
    digest = sha256()
    formal = []
    milestones = []
    failure = None
    def advance(action):
        nonlocal frame
        if int(frame.state.vector[6]) == 5 and frame.state.vector[3] >= 39:
            milestones.append(dict(step=len(moves), **public(frame)))
        digest.update(fingerprint(frame))
        moves.append(action)
        frame = step(owner,frame,action)
    for index, action in enumerate(record['actions'][:stop]):
        if (frame.page == 'REST_PROCEED' and 110 <= action < 117 and
                frame.supported_actions[171] and not frame.supported_actions[action]):
            formal.append(dict(index=index, before_action=action, floor=int(frame.state.vector[3]),
                               observed_permitted=public(frame)['legal'], inserted=171))
            advance(171)
        if not frame.supported_actions[action]:
            failure = dict(source_step=index, expected_action=action, **public(frame))
            break
        advance(action)
    double = model.make_engine()
    session = model.make_session(double)
    again = session.reset(seed, ascension=20, final_act=True)
    second_digest = sha256()
    for action in moves:
        assert again.supported_actions[action]
        second_digest.update(fingerprint(again))
        again = step(session,again,action)
    assert digest.digest() == second_digest.digest() and frame.state.vector == again.state.vector
    assert frame.supported_actions == again.supported_actions and frame.done == again.done
    backend = engine._source._current
    result = dict(edition=build, signature=model.interface_signature().metadata(),
                  source=source, seed=seed, ascension=20, final_act=True, actions=moves,
                  milestones=milestones, trace=digest.hexdigest(), inserted_continue=formal,
                  first_substantive_difference=failure, end=public(frame), independent_replay=True,
                  raw_task=list(backend.raw_base[23:30]),
                  end_raw_mapping=[[b.simulator_id,b.policy_id] for b in backend.bindings])
    write(HERE_OUT/(name+'.json'), result)
    print(name,len(moves),result['end'],failure,flush=True)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('source')
    parser.add_argument('name')
    parser.add_argument('--edition',default=DEFAULT)
    parser.add_argument('--stop',type=int)
    cfg = parser.parse_args()
    port(cfg.source,cfg.name,cfg.edition,cfg.stop)
