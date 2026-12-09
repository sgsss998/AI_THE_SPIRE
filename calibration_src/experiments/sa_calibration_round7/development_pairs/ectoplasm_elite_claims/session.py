"""Bind the blocked chest purse and two observed elite pickup modifiers to their live reward owner."""
from experiments.reward_ui_adapter.adapter import Unsupported, require
from ...development_rewards.late_gaps.value_receipts import Checked
from ...event_results.session import deck, relic_id, relics
from ...linked_loot import chests
from ..discovery_mechanics.elite_bowl import Bowl, BOWL
from ..elite_modifiers.session import Egg

ECTOPLASM = relic_id('ECTOPLASM')
MOLTEN = relic_id('MOLTEN_EGG')
BOWL_PARTY = frozenset(relic_id(k) for k in ('ECTOPLASM', 'HORN_CLEAT'))
EGG_PARTY = frozenset(relic_id(k) for k in ('RING_OF_THE_SNAKE', 'TINY_CHEST', 'MATRYOSHKA', 'AKABEKO',
                                            'PEN_NIB', 'CERAMIC_FISH'))


class BlockedChest(chests.Chest):
    def step(self, action, *, token):
        operation, wire = self._actions.get(action, (None, None))
        if operation != 'gold':
            return super().step(action, token=token)
        before = self.p
        require(self.active and token == self.token and self.provider.peek() == before and not self.selecting,
                'Expired blocked treasure claim')
        require(ECTOPLASM in dict(relics(before.base)) and self.rows == chests.rows(self.provider, before),
                'Treasure cash source changed')
        row = wire - 81
        require(0 <= row < len(self.rows) and self.rows[row][0] == 4 and self.rows[row][1] > 0,
                'Action does not point at this gold bag')
        remaining = self.rows[:row] + self.rows[row+1:]
        self.active = False
        self.p = self.provider.step(wire)
        after = self.p.base
        require(self.p.step_count == before.step_count + 1 and before.base[:322] == after[:322]
                and before.base[706:] == after[706:] and deck(before.base) == deck(after),
                'Ectoplasm treasure changed an asset')
        self.rows = chests.rows(self.provider, self.p)
        require(self.rows == remaining, 'Treasure consumed an unrelated linked reward')
        self.active = True
        self._publish()
        return self.view


def replacement(owner):
    if type(owner) not in (chests.Chest, Checked) or not owner.active or owner.p != owner.provider.peek():
        return None
    held = frozenset(k for k, counter in relics(owner.p.base))
    if type(owner) is chests.Chest:
        if held == {ECTOPLASM} and not owner.selecting and any(k == 4 and n > 0 for k,n in owner.rows):
            return BlockedChest
        return None
    if owner.bundle is not None or owner.p.base[5:10] != (20,2,0,4,0) or owner.cash is not None:
        return None
    # The recorded public state is after the purse was collected. Earlier purse ownership stays with Checked.
    if sorted(r[0] for r in owner.rows) != [1,1,1,2,6]:
        return None
    drop, = (int(r[1]) for r in owner.rows if r[0] == 2)
    if drop == BOWL and held == BOWL_PARTY:
        return Bowl
    if drop == MOLTEN and held == EGG_PARTY:
        return Egg
    return None


def install(engine):
    if getattr(engine, '_verified_chest_and_elite_claims', False):
        return engine
    control = engine._inner.delegate
    previous = control._capture
    def capture(source):
        frame = previous(source)
        if frame.page != 'COMBAT_REWARD':
            return frame
        old = control._reward
        cls = replacement(old)
        if cls is None:
            return frame
        new = object.__new__(cls)
        new.__dict__.update(vars(old))
        try:
            if cls is not BlockedChest and new._read() != old.rows:
                return frame
            new._publish()
        except Unsupported:
            return frame
        if old.frame().policy != new.frame().policy or new._actions != old._actions:
            return frame
        control._reward = new
        return previous(source)
    control._capture = capture
    engine._verified_chest_and_elite_claims = True
    return engine


def project(frame, engine):
    from dataclasses import replace
    if frame.page != 'COMBAT_REWARD' or frame.action_gaps != ('native_reward_legal_oracle_partial',):
        return frame
    owner = engine._inner.delegate._reward
    if type(owner) is not BlockedChest or not owner.active or owner.selecting or owner.provider.peek() != owner.p:
        return frame
    before = owner.p.base
    if owner.p.step_count != frame.engine_steps or any(before[17:17+int(before[16])]):
        return frame
    if owner.rows != chests.rows(owner.provider, owner.p) or owner.frame().policy.unknown_actions:
        return frame
    expected = {}
    for j,(kind,item) in enumerate(owner.rows):
        if kind == 2 and item != chests.BELT:
            return frame
        expected[171 if kind==6 else 110+j] = ({2:'relic',4:'gold',5:'key',6:'leave'}[kind],81+j)
    if expected != owner._actions or set(expected) != {a for a,on in enumerate(frame.supported_actions) if on}:
        return frame
    physical = owner.provider.backend._env
    for operation, wire in expected.values():
        twin = physical.clone()
        if not twin.is_valid(wire) or not twin.step(wire):
            return frame
        v = tuple(twin.observe())
        wish = list(before[:112])
        if operation == 'key':
            wish[14] = 1
        elif operation == 'relic':
            i = 32+2*int(wish[23]);wish[i:i+2] = [chests.BELT,0]
            wish[23] += 1;wish[16] += 2
        if tuple(wish[:6]) != v[:6] or tuple(wish[10:26]) != v[10:26] or tuple(wish[32:112]) != v[32:112] or deck(before)!=deck(v):
            return frame
        if operation=='leave':
            if v[6]!=5:return frame
        else:
            remain = [r for i,r in enumerate(owner.rows) if (r[0] not in (2,5) if operation in ('key','relic') else i!=wire-81)]
            if [(int(v[k]),int(v[k+1])) for k in range(322,706,6) if v[k]]!=remain:return frame
    return replace(frame,policy_mask=frame.supported_actions,action_gaps=())
