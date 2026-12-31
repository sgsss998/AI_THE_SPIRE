"""An elite's Singing Bowl immediately adds a max-health alternative to an unclaimed card reward."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from experiments.reward_ui_adapter.adapter import require
from ...reward_carry.emerald import Emerald
from ...elite_claims import session as elite
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version

BOWL=elite.cards.BOWL
START={elite.game.relic_id('ORICHALCUM'),elite.game.relic_id('RING_OF_THE_SNAKE')}
OPTION=(14,0,0,0,0,1)
TAG='+burning-elite-bowl-v1'

class Bowl(Emerald):
    def _physical(self):
        p=self.p
        if BOWL not in dict(elite.game.relics(p.base)) or not any(p.base[k]==1 for k in range(322,706,6)):
            return super()._physical()
        raw=self.provider.backend._current
        require(not p.event and p.step_count==raw.engine_steps and p.base==raw.raw_base and
                p.base[5:10]==(20,2,0,4,0) and raw.packet_sha256==raw.choice_metadata['packet_sha256'],
                'Stale elite reward packet')
        rows=[]
        types={1:'CARD',3:'POTION',4:'GOLD',5:'KEY',6:'SKIP',14:'SINGING_BOWL'}
        for i,data in enumerate(raw.choice_metadata['choices']):
            k=322+6*i
            row=p.base[k:k+6]
            kind,wire,upgrade,bundle,flags,legal=row
            loc=data['source_ref']
            require(data['described'] and loc['container']=='displayed_reward_actions' and
                    data['slot']==loc['public_slot']==i and loc['base_offset']==k and data['sim_action']==81+i and
                    data['kind']==kind and data['kind_name']==types.get(kind) and data['parameters']==row[1:5] and
                    data['legal']==p.mask146[81+i]==legal and bundle==flags==0 and (kind==3 or legal),
                    'Unexpected identity or legality at the elite reward')
            if kind==1:
                c=data['card_identity']
                require(wire==c['observation_id'] and wire-1==c['enum_id'] and upgrade in (0,1) and
                        c['native_id']==self.provider.backend._backend.CARD_IDS[int(wire)-1],'Wrong physical card')
            else:
                require(upgrade==0 and (kind!=5 or wire==1 and not p.base[13]),'Invalid non-card choice')
            rows.append(row)
        kinds=[r[0] for r in rows]
        require(kinds.count(1)==3 and all(kinds.count(k)<=1 for k in types if k!=1) and
                rows[-2:]==[(6,0,0,0,0,1),OPTION] and not any(p.base[322+len(rows)*6:706]) and
                not any(p.mask146[81+len(rows):]),'The bowl must be the alternative to precisely one physical card bundle')
        return rows

    def step(self,action,*,token):
        operation,index=self.choices.get(action,(None,None))
        if operation!='relic':return super().step(action,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek() and
                self.rows[index][:2]==(2,BOWL),'Expired Singing Bowl pickup')
        before=self.p
        keep=[r for j,r in enumerate(self.rows) if j!=index]
        expected=list(before.base[:112])
        slot=32+2*int(expected[23]);expected[23]+=1;expected[slot:slot+2]=[BOWL,0]
        self.active=False
        self.p=self.provider.step(81+index)
        current=self.p.base
        self.rows=self._read()
        if any(r[0]==1 for r in keep):keep.append(OPTION)
        require(self.p.step_count==before.step_count+1 and list(current[:112])==expected and
                elite.game.deck(current)==elite.game.deck(before.base) and self.rows==keep,
                'Picking up Singing Bowl changed another resource or reward')
        self.active=True;self._publish()
        return self.view

def install(engine):
    owner=engine._inner.delegate
    capture=owner._capture
    def sync(source):
        frame=capture(source)
        old=owner._reward
        if (type(old) is Emerald and frame.page=='COMBAT_REWARD' and
            set(dict(elite.game.relics(old.p.base)))==START and any(r[:2]==(2,BOWL) for r in old.rows)):
            new=Bowl(old.provider,old.core)
            owner._reward=new
            return capture(source)
        return frame
    owner._capture=sync
    return engine

def wrap(parent):
    def make_engine(**options):return install(parent.make_engine(**options))
    class Public(Projected):
        def project(self,frame):
            return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,('development_pairs/discovery_mechanics/elite_bowl.py',))
    return SimpleNamespace(__name__=parent.__name__+'.elite_bowl',make_engine=make_engine,make_session=make_session,
                           interface_signature=signature,checks=parent.checks)
