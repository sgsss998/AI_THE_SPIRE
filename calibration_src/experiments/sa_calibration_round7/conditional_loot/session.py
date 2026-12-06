"""Compose retail bottle, emerald-key, event relic and blocked-purse rules without coupling their slots."""
from types import SimpleNamespace

from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..development_rewards.encounters import session as room
from ..development_rewards.late_gaps import elite_bottle
from ..reward_carry import emerald
from ..elite_claims import session as elites
from ..late_shops.acquisitions.session import ORIG

LIGHTNING = room.game.relic_id('BOTTLED_LIGHTNING')
URN = room.game.relic_id('BIRD_FACED_URN')
INERT = {room.game.relic_id(n) for n in ('ECTOPLASM','MERCURY_HOURGLASS','FROZEN_EGG','BOTTLED_LIGHTNING')}


class BurningBottle(elite_bottle.Bottled,emerald.Emerald):
    _physical = _local_dependencies(emerald.Emerald._physical,pickups=SimpleNamespace(COUNTS={LIGHTNING:0}))

    def _read(self):
        return self._physical()


class DeadAdventurer(elites.Elite):
    def __init__(self,provider,core):
        self.provider,self.core,self.p = provider,core,provider.peek()
        self.rows = self._read()
        v = self.p.base
        require(set(dict(room.game.relics(v)))<=INERT and room.ECTO in dict(room.game.relics(v))
                and not any(v[17:22]) and ORIG['ordinary'].get('BIRD_FACED_URN')==URN,
                'Unverified combination at the dead adventurer')
        require([r[0] for r in self.rows]==[4,1,1,1,2,6] and self.rows[4][1]==URN and self.rows[0][1]>0,
                'Additional or unbound event goods')
        self.bundle,self.memory,self.active = None,set(),True
        self._publish()

    _read = room.Room._read

    def step(self,action,*,token):
        op,index = self.choices.get(action,(None,None))
        if op=='gold':
            return room.Room.step(self,action,token=token)
        if op!='relic':
            return super().step(action,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Expired event relic')
        before = self.p
        v = before.base
        remaining = self.rows.copy()
        row = remaining.pop(index)
        require(row[1]==URN and not any(k==URN for k,n in room.game.relics(v)),'Wrong event relic or duplicate')
        self.active=False
        self.p = self.provider.step(81+index)
        self.rows = self._read()
        expected=list(v[:112])
        position=32+2*int(v[23])
        expected[23]+=1
        expected[position:position+2]=[URN,0]
        require(self.p.step_count==before.step_count+1 and list(self.p.base[:112])==expected and
                room.game.deck(v)==room.game.deck(self.p.base) and self.rows==remaining,'Event relic changed other assets')
        self.active=True
        self._publish()
        return self.view


def install(engine):
    owner=engine._inner.delegate
    previous=owner._capture

    def capture(source):
        before=owner._prior
        f=previous(source)
        if (f.page!='REWARD_UNVERIFIED' or owner._reward is not None or not before or source.done
                or before.engine_steps+1!=source.engine_steps):
            return f
        v,w=before.state.vector,source.state.vector
        if (v[5:8]!=(20,9,1) or w[5:10]!=(20,2,0,v[8],0) or not w[0] or v[3:6]!=w[3:6]
                or room.game.deck(v)!=room.game.deck(w) or list(dict(room.game.relics(v)))!=list(dict(room.game.relics(w)))):
            return f
        actors=room.enemy_receipt(engine._source._env,source.engine_steps)
        if not actors or any(m['escaping'] for m in actors): return f
        try:
            if (v[8]==4 and set(dict(room.game.relics(w)))=={room.SOZU} and not w[13] and not any(w[17:22])):
                reward=BurningBottle(owner._provider,owner._delegate)
            elif (v[8]==3 and getattr(owner,'_carry_event',None)==(v[3],room.carry.DEAD)
                  and [m['id'] for m in actors]==['SENTRY']*3):
                reward=DeadAdventurer(owner._provider,owner._delegate)
            else:
                return f
        except Unsupported:
            return f
        owner._reward=reward
        return previous(source)

    owner._capture=capture
    return engine
