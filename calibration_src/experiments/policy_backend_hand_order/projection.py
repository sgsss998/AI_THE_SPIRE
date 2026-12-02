"""Translate OBS4 storage coordinates to display coordinates after reversible hand choices."""
from copy import deepcopy
from dataclasses import dataclass

from silent_env.observation import base_observation_digest

HAND_TASKS = frozenset({'EXHAUST_MANY','GAMBLE','DISCARD','RETAIN','FORETHOUGHT_MANY'})
# Verified against v2 schema: base hand, HAND choices, individual retain bits.
HAND_BASE_BLOCKS = ((1253,6), (322,6), (1730,1))

@dataclass(frozen=True)
class HandOrder:
    active: bool
    remaining: tuple[int,...]
    selected: tuple[int,...]

    @property
    def all(self):
        return self.remaining + self.selected

    @classmethod
    def from_packet(cls, packet):
        selection = packet['selection']
        n = packet['counts']['hand']
        active = selection['combat_select_active'] and selection['task_name'] in HAND_TASKS
        if not active:
            return cls(False, tuple(range(n)), ())
        order = selection['candidate_hand_display_order']
        selected = tuple(selection['selected_original_slots_in_order'])
        rows = packet['choices']
        if (not selection['multi_task'] or len(rows) != n or any(type(v) is not int for v in (*order,*selected))
                or sorted(order) != list(range(n)) or len(set(selected)) != len(selected)
                or not set(selected).issubset(order)):
            raise ValueError('Malformed stable-to-visible HAND coordinates')
        for i, row in enumerate(rows):
            if (row['slot'] != i or row['sim_action'] != 81+i or row['kind_name'] != 'CARD'
                    or row['source_ref']['container'] != 'bc.cards.hand' or row['source_ref']['public_slot'] != i):
                raise ValueError('HAND does not have one source-bound card per stable slot')
        return cls(True, tuple(i for i in order if i not in selected), selected)


def project(base, extras, positions):
    """Apply the same bijection to S rows and published references, preserving unknown markers."""
    if len(base) != 1761 or extras['base_sha256'] != base_observation_digest(base):
        raise ValueError('Original v2 supplement is not bound to this storage frame')
    if not positions.active:
        return base, extras
    order = positions.all
    if sorted(order) != list(range(len(order))) or len(order) > 10:
        raise ValueError('Invalid HAND partition')
    new = list(base)
    for offset, width in HAND_BASE_BLOCKS:
        for row, slot in enumerate(order):
            new[offset+width*row:offset+width*(row+1)] = base[offset+width*slot:offset+width*(slot+1)]
    result = deepcopy(extras)
    group = result['groups']['hand_dynamics']
    if group['availability'] == 'observed':
        if len(group['value']) != len(order):
            raise ValueError('HAND dynamic row count differs from hand')
        group['value'] = [group['value'][slot] for slot in order]
    refs = result['groups']['choice_bindings']
    if refs['availability'] == 'observed':
        raw = refs['value']
        if len(raw) != len(order):
            raise ValueError('HAND reference row count differs from hand')
        # HAND choices must identify this occurrence in storage. Duplicate IDs
        # cannot substitute for an instance. Rebase both row index and pointer.
        if any(value != i+1 for i,value in enumerate(raw)):
            raise ValueError('HAND source references disagree with occurrence slots')
        inverse = {slot:row for row,slot in enumerate(order)}
        refs['value'] = [1+inverse[raw[slot]-1] for slot in order]
    result['base_sha256'] = base_observation_digest(new)
    return tuple(new), result
