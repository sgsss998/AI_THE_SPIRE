"""Select, undo, confirm and discard the bottle independently on the natural third-act hand."""
from hashlib import sha256
from pathlib import Path
from experiments.sa_calibration_round7.selection_inventory import physical
from experiments.sa_calibration_round7.selection_inventory.card_potions import session as entities
from ...first import HERE, read, write
from ...automaton.verify import at, step
from . import with_hand

P = Path(__file__).resolve().parent

def run():
    route = read(P/'advanced.json')
    cases = []
    for discard_index in range(2):
        engine, public, frame = at(with_hand, route['seed'], route['actions'])
        kernel = engine._source._env
        witness = entities.extension()
        start = witness.cards(kernel)
        assert len(start[0]) == 2 and frame.state.vector[:3] == (77,81,362)
        offered = lambda f: [i for i,bit in enumerate(f.supported_actions) if bit]
        assert offered(frame) == [105,110,111] and frame.policy_mask == frame.supported_actions
        operations = []
        def take(a):
            nonlocal frame
            assert frame.policy_mask == frame.supported_actions and frame.supported_actions[a]
            operations.append(a)
            frame = step(public,frame,a)
        initial_order, _ = physical.shape(engine,frame)
        for index in (0,1):
            current_order, _ = physical.shape(engine,frame)
            take(110+current_order.remaining.index(index))
            order, _ = physical.shape(engine,frame)
            if not frame.supported_actions[179]:
                node=public
                while not hasattr(node,'pages') or not hasattr(node.pages,'_source'):
                    node=next(vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node))
                prior=node.pages._source
                print('underlying',prior.page,prior.action_gaps,offered(prior),[(a.policy_id,a.operation,a.simulator_id) for a in engine._raw.bindings],flush=True)
            assert order.selected == (index,) and frame.supported_actions[179], (order, initial_order, offered(frame), frame.page, frame.action_gaps, engine._raw.choice_metadata['selection'])
            assert witness.cards(kernel) == start
            take(179)
        if discard_index == 1:
            take(105)
            assert frame.state.vector[17] == 0 and offered(frame) == [110,111]
        current_order, _ = physical.shape(engine,frame)
        take(110+current_order.remaining.index(discard_index))
        take(172)
        after = witness.cards(kernel)
        selected = start[0][discard_index][1]
        assert selected in {r[1] for r in after[1]} and selected not in {r[1] for r in after[0]}
        assert start[0][1-discard_index][1] in {r[1] for r in after[0]}
        assert frame.state.vector[0] == 77 and frame.state.vector[12:15] == (1,1,1)
        assert frame.state.vector[17] == (0 if discard_index == 1 else 22)
        cases.append(dict(action_sequence=operations, candidates=start[0], selected_instance=selected,
                          remaining_hand=after[0], discard_pile=after[1],
                          available_after=offered(frame), hp=frame.state.vector[0], belt=frame.state.vector[17:19]))
        write(P/'HAND.json', dict(seed=route['seed'], prefix=len(route['actions']), file='advanced.json',
              source_sha256=sha256((P/'hand.py').read_bytes()).hexdigest(),
              original_hand=physical.original(), original_potion=read(P/'RESULT.json')['archive'], cases=cases))
        print('checked discard', discard_index, selected, flush=True)

if __name__ == '__main__':
    run()
