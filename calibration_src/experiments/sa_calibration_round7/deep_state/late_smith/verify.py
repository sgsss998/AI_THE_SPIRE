"""Late-act public upgrades retain the exact card, cancel and inventory semantics."""
from pathlib import Path
from experiments.wing_removal_640.session import current_deck
from silent_env.runtime import StaleFrameError
from ..endgame_search.tournament import HERE as SEARCH, read, write, at, step
from ...smith_shift.original import check as original
from . import candidate

HERE = Path(__file__).resolve().parent


def run():
    record = read(SEARCH / 'early_keys/no-normality-f43-111.json')
    prefix = record['actions'][:1038]
    paths = []
    for action in (115,120,124,127):
        e,s,room = at(candidate,record['seed'],prefix)
        assert room.state.vector[3:7] == (49,3,20,7)
        cards = current_deck(e)
        grid = step(s,room,111)
        positions = e._r7_picker.positions
        assert len(positions) == 22 and tuple(int(x)-203 for x in grid.state.vector[2684:2684+22]) == positions
        selected = step(s,grid,action)
        assert selected.state.vector[28] == 1 and selected.state.vector[325+6*(action-110)] == 1
        back = step(s,selected,173)
        assert back.state.vector == grid.state.vector
        discarded = None
        if action == 115:
            slot = next(i for i in range(5) if back.supported_actions[105+i])
            discarded = int(back.state.vector[17+slot])
            back = step(s,back,105+slot)
            assert not back.state.vector[17+slot] and current_deck(e) == cards
        fire = step(s,back,173)
        assert fire.state.vector[:17] == room.state.vector[:17] and fire.state.vector[22:898] == room.state.vector[22:898]
        assert fire.state.vector[17:22] == back.state.vector[17:22] and fire.supported_actions[111]
        try:
            step(s,grid,173)
        except StaleFrameError:
            pass
        else:
            raise AssertionError('A consumed smith decision remained legal')
        leave = step(s,step(s,step(s,fire,111),action),172)
        pos = positions[action-110]
        old = cards[pos]
        assert current_deck(e) == cards[:pos]+((old[0],old[1]+1,*old[2:]),)+cards[pos+1:]
        assert step(s,leave,171).state.vector[6] == 5
        paths.append(dict(action=action, card=e._source._backend.CARD_IDS[old[0]-1], position=pos, discarded=discarded))
    known = read(HERE.parents[1] / 'smith/RESULT.json')['cases']
    write(HERE/'RESULT.json',dict(seed=record['seed'],prefix=len(prefix),positions=len(positions),branches=paths,
                                  retail_controls=original(), retail_known_runs=[c['raw_before'] for c in known]))


if __name__ == '__main__':
    run()
