"""An elite's green key may be claimed independently before or after its relic."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame,Unsupported,require
from ..elite_claims import session as rule,pickups
from ..treasure_claims.session import KIND

class Emerald(pickups.Extra):
    def _physical(self):
        p=self.p;b=p.base;raw=self.provider.backend._current
        require(raw.engine_steps==p.step_count and raw.raw_base==b and not p.event and b[5:10]==(20,2,0,4,0)
                and raw.packet_sha256==raw.choice_metadata.get('packet_sha256'),'Expired burning elite')
        rows=[]
        for i,d in enumerate(raw.choice_metadata['choices']):
            k=322+6*i;x=b[k:k+6];ref=d['source_ref'];kind=int(x[0])
            require(d['described'] and d['slot']==ref['public_slot']==i and ref['base_offset']==k and ref['container']=='displayed_reward_actions'
                    and d['kind']==kind and d['kind_name']=={1:'CARD',2:'RELIC',3:'POTION',4:'GOLD',5:'KEY',6:'SKIP'}.get(kind)
                    and d['sim_action']==81+i and d['parameters']==x[1:5] and p.mask146[81+i]==d['legal']==x[5]
                    and x[3:5]==(0,0) and (kind==3 or x[5]) and (kind==1 or x[2]==0),'Changed burning elite reward row')
            if kind==1:
                c=d['card_identity'];cid=int(x[1])-1
                require(c['enum_id']==cid and c['observation_id']==x[1] and c['native_id']==self.provider.backend._backend.CARD_IDS[cid],'Wrong elite card')
            if kind==2:require(x[1] in pickups.COUNTS and x[1] not in dict(rule.game.relics(b)),'Unverified elite relic')
            if kind==5:require(x[1]==1 and b[13]==0,'Unexpected or already-owned emerald key')
            rows.append(x)
        counts=[x[0] for x in rows]
        require(counts[-1:]==[6] and all(counts.count(k)<=1 for k in (2,3,4,5,6)) and len(rows)<=10 and
                not any(b[322+6*len(rows):706]) and not any(p.mask146[81+len(rows):]),'Truncated burning elite menu')
        return rows

    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();v=self.p.base;self.rows=self._read()
        ks=[x[0] for x in self.rows];held=dict(rule.game.relics(v))
        num=max(1,3+int(pickups.rid('QUESTION_CARD') in held)-2*int(rule.BUSTED in held))
        require(ks.count(1)==num and all(ks.count(t)==1 for t in (2,4,5,6)) and not set(held)&(rule.BLOCKED-{rule.ECTO}),
                'Unexpected elite or key awards')
        self.bundle,self.memory,self.active=None,set(),True;self._publish()

    def _publish(self):
        super()._publish()
        if self.bundle is not None:return
        item=next(((j,r) for j,r in enumerate(self.rows) if r[0]==5),None)
        if not item:return
        j,row=item;pos=sum(any(q[0]==k for q in self.rows) for k in (4,2));aid=110+pos
        self.choices={a+int(aid<=a<170):op for a,op in self.choices.items()}
        self._actions={a+int(aid<=a<170):op for a,op in self._actions.items()}
        self.choices[aid]=('green',j);self._actions[aid]=('green',81+j)
        view=self.view.policy;v=list(view.base1761);k=322+6*pos;v[k+6:706]=v[k:700];v[k:k+6]=row
        self.view=Frame(self.token,replace(view,base1761=tuple(v),mask189=tuple(i in self._actions for i in range(189))))
    def step(self,a,*,token):
        kind,j=self.choices.get(a,(None,None))
        if kind!='green' and not (kind=='gold' and rule.ECTO in dict(rule.game.relics(self.p.base))):
            return super().step(a,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Expired elite key or purse')
        self.active=False;prev=self.p;want=list(prev.base[:112]);remaining=self.rows.copy();remaining.pop(j)
        if kind=='green':want[13]=1
        self.p=self.provider.step(81+j);self.rows=self._read();w=self.p.base
        require(self.p.step_count==prev.step_count+1 and list(w[:112])==want and rule.game.deck(w)==rule.game.deck(prev.base)
                and self.rows==remaining,'Independent elite item changed other rewards')
        self.active=True;self._publish();return self.view

class EmeraldMixin:
    def _capture(self,source):
        before=self._prior;f=super()._capture(source)
        if not before or f.page!='REWARD_UNVERIFIED' or self._reward is not None or before.engine_steps+1!=source.engine_steps:return f
        v,w=before.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0) or w[13]!=0 or w[0]<=0 or v[3:6]!=w[3:6]
                or rule.game.deck(v)!=rule.game.deck(w) or list(dict(rule.game.relics(v)))!=list(dict(rule.game.relics(w)))):return f
        try:self._reward=Emerald(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)
