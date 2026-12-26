"""Separate Sensory Stone card bundles and Cursed Key's additional curse on opening a chest."""
from dataclasses import replace

from experiments.reward_ui_adapter.adapter import Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...advanced_choices import rewards as rights
from ...reward_carry import session as carry
from ...grids.colorless import COLORLESS
from ...grids.session import EVENT
from ...elite_claims.session import upgraded_rows
from ...special_loot.session import SpecialLoot, card_groups
from ...shop_range.followup.effects import Sequence
from ...event_results import session as game

STONE = EVENT['SENSORY_STONE']
Q, CROWN = (game.relic_id(name) for name in ('QUESTION_CARD', 'BUSTED_CROWN'))

class Memories(SpecialLoot):
    def __init__(self, provider, core, groups):
        self.provider, self.core, self.p = provider, core, provider.peek()
        self.rows = self._read()
        require(card_groups(self.rows) == list(range(groups)), 'Wrong number of memories')
        self.bundle, self.memory, self.active = None, set(), True
        self._publish()

    def _read(self):
        p = self.p
        b = p.base
        raw = self.provider.backend._current
        require(raw.raw_base == b and raw.engine_steps == p.step_count and b[4:10] == (3,20,2,0,3,0)
                and not p.event and len(raw.packet_sha256) == 64 and raw.packet_sha256 == raw.choice_metadata['packet_sha256'],
                'Stale Sensory Stone reward')
        rows = []
        names = self.provider.backend._backend.CARD_IDS
        for j, d in enumerate(raw.choice_metadata['choices']):
            start = 322 + 6*j
            row = b[start:start+6]
            ref = d['source_ref']
            require(d['slot'] == ref['public_slot'] == j and ref['base_offset'] == start and ref['container'] == 'displayed_reward_actions'
                    and d['described'] and d['kind'] == row[0] and d['parameters'] == row[1:5]
                    and d['sim_action'] == 81+j and d['legal'] == p.mask146[81+j] == row[5] == 1 and not row[4],
                    'Unbound memory choice')
            if row[0] == 1:
                ident = d['card_identity']
                face = int(row[1]) - 1
                require(d['kind_name'] == 'CARD' and ident['enum_id'] == face and ident['observation_id'] == face+1
                        and ident['native_id'] == names[face] and names[face] in COLORLESS
                        and row[2] in (0,1) and row[3] in range(3), 'Wrong colorless card or bundle')
            else:
                require(d['kind_name'] == 'SKIP' and row == (6,0,0,0,0,1), 'Unsupported memory reward')
            rows.append(row)
        groups = card_groups(rows)
        held = dict(game.relics(b))
        width = max(1, 3 + (Q in held) - 2*(CROWN in held))
        require(rows and rows[-1] == (6,0,0,0,0,1) and all(x[0] == 1 for x in rows[:-1])
                and groups == list(range(len(groups))) and all(sum(x[0]==1 and x[3]==g for x in rows) == width for g in groups)
                and rows == upgraded_rows(rows,held) and not any(b[322+len(rows)*6:706]) and not any(p.mask146[81+len(rows):]),
                'Incomplete colorless reward groups')
        return rows


def stone_origin(before, after):
    v, w = before.state.vector, after.state.vector
    if (v[4:10] != (3,20,1,0,3,STONE) or w[4:10] != (3,20,2,0,3,0) or v[1:6] != w[1:6] or v[10:112] != w[10:112]
            or game.deck(v) != game.deck(w) or w[0] <= 0 or game.CERAMIC in dict(game.relics(v))):
        return None
    offered = [(8,j,0,0,0,1) for j in range(3)]
    if [v[322+6*j:328+6*j] for j in range(3)] != offered or any(v[340:706]):
        return None
    return {0:1, 5:2, 10:3}.get(v[0]-w[0])


def cursed_open(owner, before, after):
    v, w = before.state.vector, after.state.vector
    if (v[5:10] != (20,6,0,6,0) or carry.CURSED not in dict(game.relics(v)) or
            getattr(owner,'_carry_chest',(None,None))[0] != before.engine_steps):
        return False
    stream = Sequence(owner._carry_chest[1])
    pool = carry.pool()
    name = pool[stream.integer(len(pool))]
    wire = list(owner._provider.backend._backend.CARD_IDS).index(name)+1
    if (carry.reader().random_state(owner._provider.backend._env)[:3] != stream.state()
            or game.deck(w) != game.deck(v) + ((wire,0),) or w[22] != v[22]+1):
        return False
    corrected = list(v)
    corrected[22] = w[22]
    corrected[706:898] = w[706:898]
    return carry.chest.opened(replace(before,state=replace(before.state,vector=tuple(corrected))), after)


def install(engine):
    owner = engine._inner.delegate
    previous = owner._capture
    def capture(source):
        before = owner._prior
        frame = previous(source)
        if (not before or before.engine_steps+1 != source.engine_steps or source.done
                or owner._reward is not None or frame.page != 'REWARD_UNVERIFIED'):
            return frame
        try:
            groups = stone_origin(before,source)
            if groups:
                owner._reward = Memories(owner._provider, owner._delegate, groups)
            elif cursed_open(owner,before,source):
                owner._reward = rights.Chest(owner._provider, owner._delegate)
            else:
                return frame
        except Unsupported:
            return frame
        return previous(source)
    owner._capture = capture
    return engine


project = _local_dependencies(rights.project,SOURCES=rights.SOURCES+(Memories,))
