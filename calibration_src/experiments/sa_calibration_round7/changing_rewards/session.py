"""Opening the Singing Bowl and collecting an Ectoplasm purse both change the remaining reward menu."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import require
from ..reward_family import certified
from ..combat_rewards.mushroom_reward import MushroomReward,read_rows
from ..development_rewards.encounters import session as room
from ..special_loot import session as cards


class SingingPickup(certified.Elite):
    def _read(self):
        if cards.BOWL in dict(room.game.relics(self.p.base)):
            return cards.rows_for(self.p,self.provider,rooms=(4,))
        return super()._read()

    def step(self,action,*,token):
        kind,index=self.choices.get(action,(None,None))
        if kind!='relic' or self.rows[index][1]!=cards.BOWL:
            return super().step(action,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Expired Singing Bowl')
        before=self.p
        v=before.base
        remaining=self.rows.copy()
        remaining.pop(index)
        require(cards.BOWL not in dict(room.game.relics(v)) and all(r[0]!=14 for r in remaining),'Existing Singing Bowl')
        self.active=False
        self.p=self.provider.step(81+index)
        expected=list(v[:112])
        expected[23]+=1
        j=32+2*int(v[23])
        expected[j:j+2]=[cards.BOWL,0]
        self.rows=self._read()
        extras=[(14,0,0,g,0,1) for g in cards.card_groups(remaining)]
        require(self.p.step_count==before.step_count+1 and tuple(expected)==self.p.base[:112]
                and room.game.deck(v)==room.game.deck(self.p.base) and self.rows==remaining+extras,
                'Unexpected card group, added maximum HP choice, or immediate relic effect')
        self.active=True
        self._publish()
        return self.view


class MushroomPurse(MushroomReward):
    def step(self,action,*,token):
        op,eid=self._actions.get(action,(None,None))
        if op!='claim' or self.rows[eid-81][0]!=4:
            return super().step(action,token=token)
        require(self.active and self.token==token and self.packet==self.provider.peek()
                and room.ECTO in dict(room.game.relics(self.packet.base)),'Expired blocked mushroom purse')
        self.active=False
        before=self.packet
        remaining=self.rows.copy()
        remaining.pop(eid-81)
        self.packet=self.provider.step(eid)
        self.rows=read_rows(self.packet,self.provider)
        require(self.packet.step_count==before.step_count+1 and self.packet.base[:322]==before.base[:322]
                and self.packet.base[706:]==before.base[706:] and self.rows==remaining,'Blocked purse affected another item')
        self.active=True
        self._publish()
        return self.view


def install(engine):
    owner=engine._inner.delegate
    prior=owner._capture
    def capture(source):
        before=owner._prior
        f=prior(source)
        if (not before or before.engine_steps+1!=source.engine_steps or source.done or f.page!='COMBAT_REWARD'
                or before.state.vector[6]!=9 or any(source.state.vector[17:22])):
            return f
        reward=owner._reward
        if type(reward) is certified.Elite and any(r[:2]==(2,cards.BOWL) for r in reward.rows):
            owner._reward=SingingPickup(owner._provider,owner._delegate)
        elif type(reward) is MushroomReward and room.ECTO in dict(room.game.relics(source.state.vector)):
            held=set(dict(room.game.relics(source.state.vector)))
            if not held<={room.ECTO,room.game.relic_id('PEACE_PIPE')}:return f
            owner._reward=MushroomPurse(owner._provider,owner._delegate)
        else:
            return f
        return prior(source)
    owner._capture=capture
    return engine


def project(f,engine):
    if (f.page not in ('COMBAT_REWARD','CARD_REWARD') or any(f.state.vector[17:22])
            or set(f.action_gaps)-{'native_reward_legal_oracle_partial'}):return f
    reward=engine._inner.delegate._reward
    if not isinstance(reward,(SingingPickup,MushroomPurse)) or not reward.active:return f
    packet=reward.p if isinstance(reward,SingingPickup) else reward.packet
    view=reward.frame().policy
    if (packet!=reward.provider.peek() or packet.step_count!=f.engine_steps or view.unknown_actions
            or set(reward._actions)!={i for i,b in enumerate(f.supported_actions) if b}):return f
    return replace(f,action_gaps=(),policy_mask=f.supported_actions)
