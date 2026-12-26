"""Keep the number of selectable shop rows distinct from the total visible shelf size."""
from dataclasses import replace

from experiments.common_relic193.rules import card_id, relic_id
from silent_env.observation import schema
from experiments.ordinary_events193.session import EventSession
from experiments.ordinary_reward_inventory193.session import InventoryEngine, InventorySession
from experiments.policy_setup_confirmation.combined import _Inner
from experiments.public_hand_fees.session import SUFFIX
from experiments.public_shop.session import check, shop_rows

FEATURE = '+ordinary-shop-affordable-rows-v1'
RING_MASK = (relic_id('RING_OF_THE_SNAKE'), 0, relic_id('SMILING_MASK'), 0)
STONE = (relic_id('PHILOSOPHERS_STONE'), 0)
COFFEE_FACE = (relic_id('COFFEE_DRIPPER'), 0, relic_id('GREMLIN_VISAGE'), 0)
RING = (relic_id('RING_OF_THE_SNAKE'), 0)
FIRE = schema()['enums']['Potion']['FIRE_POTION']+1
PURGEABLE = {card_id(k) for k in ('STRIKE_GREEN','DEFEND_GREEN','NEUTRALIZE','SURVIVOR')}


def reviewed_inventory(v):
    if v[3] < 1 or v[4:10] != (1,20,8,0,1,0) or v[23] not in (0,1,2):
        return None
    end = 32+int(v[23])*2
    rows = v[32:end]
    if any(v[end:112]) or rows not in ((), RING, RING_MASK, STONE, COFFEE_FACE):
        return None
    # Only the existing native full-inventory capture and ordinary two-slot inventories with room.
    if not ((v[16]==2 and 0 in v[17:19] and not any(v[19:22])) or
            (not rows and v[16:22]==(3,FIRE,FIRE,FIRE,0,0))):
        return None
    if v[22] not in range(1,61) or not any(c in PURGEABLE for c in v[706:898:2]):
        return None
    return rows


def reviewed_shelf(v, rows):
    inventory=reviewed_inventory(v)
    if inventory is None or not any(slot<13 for slot,_ in rows):
        return None
    if inventory==RING_MASK and any(slot==13 and row[3]!=50 for slot,row in rows):
        return None
    return inventory


class ShopInner(_Inner):
    def __init__(self, original):
        check(type(original) is _Inner and original._current is None and original.shop_page is None,
              'Shop extension requires an unused normal environment')
        self._core, self.delegate, self._lock = original._core, original.delegate, original._lock
        self._current = self._parent = self._page = self._result_action = None
        self._shop_reset()

    def _shelf(self):
        parent = super()._shelf()
        v = self._parent.state.vector
        source = self._core._session._current
        check(self.delegate._delegate is self._core and self.delegate._current is self._parent
              and source.engine_steps==self._parent.engine_steps,
              'Shelf and inventory from different engine steps')
        rows=shop_rows(v)
        inv=reviewed_shelf(v,rows)
        if inv is None:
            return parent
        # Unsupported modifiers, no proved purgeable card, or completely sold-out inventory keep the older state.
        public_count=sum(int(row[5]) for _,row in rows)
        if inv in (RING_MASK,STONE,COFFEE_FACE):
            for index,(slot,row) in enumerate(rows):
                if not row[5] or not source.backend_mask[81+slot]:
                    continue
                if slot < 7 and v[22]<60:
                    self._commands[110+index]=slot
                elif slot==13:
                    self._commands[110+index]=slot
        public=parent.state.vector
        self._current=replace(parent,state=replace(parent.state,vector=public[:1769]+(public_count,)+public[1770:]),
            supported_actions=tuple(i in self._commands for i in range(len(parent.supported_actions))))
        return self._current


class ShopProgressMixin:
    def __init__(self):
        super().__init__()
        old=self._inner
        check(self._legacy._delegate is old and self._source is old._core._session, 'Expected shared shop backing')
        self._inner=ShopInner(old)
        self._legacy._delegate=self._inner
        self._normal_shop_stack=(self._legacy,self._inner,self._source)

    def reset(self,seed,**kwargs):
        with self._lock:
            self._legacy,self._inner,self._source=self._normal_shop_stack
            return super().reset(seed,**kwargs)

    def reset_fixture(self,request):
        with self._lock:
            if request.get('op')!='replay_public_grid':
                self._legacy,self._inner,self._source=self._normal_shop_stack
            return super().reset_fixture(request)


class ShopEngine(ShopProgressMixin,InventoryEngine):
    pass


class ShopSession(InventorySession):
    def _tag(self,f):
        f=super()._tag(f)
        return replace(f,state=replace(f.state,state_version=f.state.state_version.removesuffix(SUFFIX)+FEATURE+SUFFIX))


def make_session(backing=None):
    b=ShopEngine() if backing is None else backing
    if not isinstance(b,ShopProgressMixin) or not isinstance(b,InventoryEngine):
        raise TypeError('Expected a normal shop-progress A193 environment')
    return ShopSession(EventSession(b))
