"""A physical elite relic between gold and potion, with original-receipt deck upgrades."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require,Frame
from ..special_loot.session import SpecialLoot
from ..event_results import session as events
from ..event_results.shuffle import upgraded_positions

WHET=events.relic_id('WHETSTONE')
DROPS={events.relic_id(n) for n in ('PANTOGRAPH','SMILING_MASK','ANCIENT_TEA_SET','REGAL_PILLOW','WHETSTONE')}
START={events.relic_id('RING_OF_THE_SNAKE'),events.relic_id('NEOWS_LAMENT')}


class EliteLoot(SpecialLoot):
    def __init__(self,provider,core):
        self.provider=provider;self.core=core;self.p=provider.peek();self.rows=self._read()
        require(sum(r[0]==2 for r in self.rows)==1 and sum(r[0]==1 for r in self.rows)==3
                and sum(r[0]==4 for r in self.rows)==1 and set(dict(events.relics(self.p.base)))==START,'Unwitnessed elite reward extent')
        self.bundle=None;self.memory=set();self.active=True;self._publish()

    def _read(self):
        b=self.p.base;raw=self.provider.backend._current
        require(self.p.step_count==raw.engine_steps and raw.raw_base==b and raw.packet_sha256==raw.choice_metadata['packet_sha256']
                and len(raw.packet_sha256)==64 and not self.p.event and b[5:10]==(20,2,0,4,0),'Wrong elite reward owner')
        result=[]
        for i,d in enumerate(raw.choice_metadata['choices']):
            k=322+6*i;x=b[k:k+6];ref=d['source_ref']
            require(d['slot']==ref['public_slot']==i and ref['base_offset']==k and ref['container']=='displayed_reward_actions'
                    and d['kind']==x[0] and d['kind_name']=={1:'CARD',2:'RELIC',3:'POTION',4:'GOLD',6:'SKIP'}.get(x[0])
                    and d['described'] and d['parameters']==x[1:5] and d['sim_action']==81+i and d['legal']==self.p.mask146[81+i]==x[5]
                    and (x[0]==3 or x[5]) and x[3:5]==(0,0) and (x[0]==1 or x[2]==0),'Elite physical choice changed')
            if x[0]==1:
                c=d['card_identity'];idx=int(x[1])-1
                require(c['enum_id']==idx and c['observation_id']==x[1] and c['native_id']==self.provider.backend._backend.CARD_IDS[idx],
                        'Unidentified elite card')
            if x[0]==2:require(x[1] in DROPS and x[1] not in dict(events.relics(b)),'Unknown elite relic')
            result.append(x)
        require(result and result[-1]==(6,0,0,0,0,1) and len(result)<=7 and all(sum(r[0]==k for r in result)<=1 for k in (2,3,4,6))
                and not any(b[322+6*len(result):706]) and not any(self.p.mask146[81+len(result):]),'Additional elite drops')
        return result

    def _whetstone(self,seed,vector):
        deck=list(events.deck(vector))
        eligible=[i for i,(cid,upgraded) in enumerate(deck) if not upgraded and events.TYPES[str(int(cid)-1)]=='ATTACK']
        for i in upgraded_positions(seed,int(vector[3]),eligible):deck[i]=(deck[i][0],1)
        return tuple(deck)

    def _publish(self):
        super()._publish()
        relics=[(i,r) for i,r in enumerate(self.rows) if r[0]==2]
        self.relic_control=None
        if not relics or self.bundle is not None:return
        j,r=relics[0];pos=int(any(q[0]==4 for q in self.rows));aid=110+pos
        self.relic_control=aid
        b=list(self.view.policy.base1761);start=322+6*pos
        b[start+6:706]=b[start:700];b[start:start+6]=r
        self.choices={a+int(aid<=a<170):val for a,val in self.choices.items()}
        self._actions={a+int(aid<=a<170):val for a,val in self._actions.items()}
        unknown=list(self.view.policy.unknown_actions)
        enable=True
        if r[1]==WHET:
            # An earlier random action on the current floor may have consumed the deck-upgrade stream.
            # Restrict this binding to independently agreed physical results before dispatch.
            env=self.provider.backend._env
            test=env.clone()
            require(test.steps==self.p.step_count and test.is_valid(81+j),'Wrong Whetstone replay source')
            test.step(81+j)
            enable=events.deck(test.observe())==self._whetstone(env.seed,self.p.base)
        if enable:
            self._actions[aid]=('relic',81+j);self.choices[aid]=('relic',j)
        else:
            self.relic_control=None
            b[start+5]=0
            unknown.append(aid)
        bits=tuple(i in self._actions for i in range(189))
        self.view=Frame(self.token,replace(self.view.policy,base1761=tuple(b),mask189=bits,unknown_actions=tuple(unknown)))

    def step(self,aid,*,token):
        if aid!=self.relic_control:return super().step(aid,token=token)
        require(self.active and token==self.token and self.p==self.provider.peek(),'Expired elite relic')
        self.active=False;before=self.p;v=before.base
        _,j=self.choices[aid];_,eid=self._actions[aid];relic=self.rows[j][1]
        self.p=self.provider.step(eid);w=self.p.base
        require(self.p.step_count==before.step_count+1,'Elite relic did not advance once')
        expected=list(v[:112]);slot=32+2*int(v[23]);expected[slot:slot+2]=[relic,0];expected[23]+=1
        deck=list(events.deck(v));remain=self.rows.copy();remain.pop(j)
        if relic==WHET:
            deck=self._whetstone(self.provider.backend._env.seed,v)
        self.rows=self._read()
        require(expected==list(w[:112]) and tuple(deck)==events.deck(w) and self.rows==remain,'Unmatched elite relic or physical upgrade positions')
        self.active=True;self._publish();return self.view


class EliteLootMixin:
    def _capture(self,source):
        before=self._prior;f=super()._capture(source)
        if before is None or f.page!='REWARD_UNVERIFIED' or self._reward is not None or before.engine_steps+1!=source.engine_steps:return f
        v,w=before.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0) or v[3:6]!=w[3:6] or events.deck(v)!=events.deck(w)
                or [k for k,c in events.relics(v)]!=[k for k,c in events.relics(w)]):return f
        try:self._reward=EliteLoot(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)
