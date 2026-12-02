"""Single ordinary gold award, pre-bonused by the game engine, for the Silent."""
from dataclasses import replace

from experiments.common_relic193.rules import relic_id
from experiments.combat_loot193.session import LootSetup, LootEngine, LootMaskSession
from experiments.reward_mask_parity193.session import SCREENS, project
from experiments.reward_relic_scope.session import ScopedRewardUI, _OrdinaryRewardControls
from experiments.reward_ui_adapter.adapter import RewardSession, Unsupported, require

IDOL = relic_id('GOLDEN_IDOL')
STARTERS = (relic_id('RING_OF_THE_SNAKE'), relic_id('HOVERING_KITE'))
# Ordinary fights use independent random integers 10..20 and Java round(x/4).
PARTS = {base + (base + 2)//4: (base, (base + 2)//4) for base in range(10, 21)}

def inventory(v):
    if (v[23] == 2 and v[32] in STARTERS and v[33:36] == (0, IDOL, 0)
            and not any(v[36:112])):
        return v[32:36]
    return None

def ordinary(before, after):
    if before is None or before.done or after.done or after.engine_steps != before.engine_steps+1:
        return False
    a, b = before.state.vector, after.state.vector
    return bool(inventory(a) and inventory(a) == inventory(b) and a[3] > 0 and a[16] == 2
                and a[4:10] == (1,20,9,1,5,0) and b[4:10] == (1,20,2,0,5,0)
                and a[:6] == b[:6] and a[10:26] == b[10:26] and a[706:898] == b[706:898])

class Controls(_OrdinaryRewardControls):
    def __init__(self, provider):
        self.provider = provider
        packet = provider.peek()
        self.baseline = inventory(packet.base)
        self.displayed_total = packet.base[323]
        require(self.baseline and self.displayed_total in PARTS, 'Unverified Idol ordinary bounty')
        kinds = [packet.base[i] for i in range(322, 706, 6) if packet.base[i]]
        require(kinds in ([4,1,1,1,6], [4,1,1,1,3,6]), 'Expected a single ordinary award')
        self._raw(packet)

    def _raw(self, packet):
        v = packet.base
        require(inventory(v) == self.baseline and v[4:10] == (1,20,2,0,5,0)
                and not packet.event and v[3] > 0, 'Unverified inventory or reward source')
        labels = tuple('Ring of the Snake' if rid == STARTERS[0] else f'other:{int(rid)-1}'
                       for rid in self.baseline[::2])
        require(packet.relic_ids == labels, 'Unbound relic identity')
        raw = self.provider.backend._current
        meta = raw.choice_metadata
        require(raw.engine_steps == packet.step_count and raw.raw_base == v and
                len(raw.packet_sha256) == 64 and raw.packet_sha256 == meta['packet_sha256'],
                'Unbound reward decision')
        choices = meta['choices']
        require(len(choices) == sum(bool(v[i]) for i in range(322,706,6)), 'Missing reward rows')
        for i, choice in enumerate(choices):
            j = 322 + i*6
            row = v[j:j+6]
            ref = choice['source_ref']
            require(ref['container'] == 'displayed_reward_actions' and ref['base_offset'] == j
                    and ref['public_slot'] == choice['slot'] == i and choice['sim_action'] == 81+i
                    and choice['parameters'] == row[1:5] and choice['described']
                    and choice['kind_name'] == {1:'CARD',3:'POTION',4:'GOLD',6:'SKIP'}.get(row[0])
                    and choice['legal'] == bool(row[5]) == bool(packet.mask146[81+i]),
                    'Foreign reward row or backing action')
            if row[0] == 4:
                require(i == 0 and row == (4,self.displayed_total,0,0,0,1), 'Changed ordinary bounty')
            elif row[0] == 1:
                card = choice['card_identity']
                source = self.provider.backend._backend
                require(0 < row[1] <= len(source.CARD_IDS) and card['observation_id'] == row[1]
                        and card['enum_id'] == row[1]-1 and source.CARD_IDS[int(row[1])-1] == card['native_id'],
                        'Unbound card identity')
        self.last = packet
        v = list(v)
        v[23] = 0
        v[32:112] = [0]*80
        return replace(packet, base=tuple(v), relic_ids=())

class Page(ScopedRewardUI):
    def __init__(self, provider):
        self.checked = Controls(provider)
        RewardSession.__init__(self, self.checked)

class IdolSetupMixin:
    def _capture(self, source):
        if self._ordinary_run and self._reward is None and ordinary(self._prior, source):
            try:
                self._reward = Page(self._provider)
            except Unsupported:
                pass
        return super()._capture(source)

class IdolSetup(IdolSetupMixin, LootSetup):
    pass

class IdolEngine(LootEngine):
    setup_class = IdolSetup

class IdolMaskSession(LootMaskSession):
    def _publish(self, frame, ordinary_source):
        f = super()._publish(frame, ordinary_source)
        if self._proof or not self._active or not inventory(f.state.vector):
            return f
        v = list(f.state.vector)
        v[23] = 0
        v[32:112] = [0]*80
        proof = project(replace(f, state=replace(f.state, vector=tuple(v))))
        if proof is None:
            return f
        self._proof = proof
        gaps = tuple(g for g in f.action_gaps if g not in SCREENS)
        if not proof.complete_execution:
            gaps += ('real_reward_inventory_actions_lack_verified_transitions',)
        self._frame = replace(f, policy_mask=proof.game_mask if proof.complete_execution else None,
                              action_gaps=gaps)
        return self._frame

def make_session(backing=None):
    from silent_env.silent_a20 import CurrentLegalitySession, bind_death_settlement, CurrentPolicySession, EventSession
    game = CurrentPolicySession(EventSession(backing or IdolEngine()))
    return CurrentLegalitySession(IdolMaskSession(bind_death_settlement(game)))
