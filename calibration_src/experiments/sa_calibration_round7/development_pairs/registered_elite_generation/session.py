"""Give each of Black Star's two physical relics its own button and verify each acquisition against its rules."""
from collections import Counter
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame, Unsupported, require
from ...development_rewards.encounters import chests, session as combat
from ...elite_claims import session as elite, pickups
from ...event_results import session as game
from ...special_loot import session as cards
from ...shop_range.followup import effects

STAR=game.relic_id('BLACK_STAR')
KINDS={1:'CARD',2:'RELIC',3:'POTION',4:'GOLD',5:'KEY',6:'SKIP'}
SUPPORTED={game.relic_id(k) for k in ('BLACK_STAR','ETERNAL_FEATHER','FACE_OF_CLERIC','GOLDEN_IDOL')}

def rows(provider,p):
    v=p.base;raw=provider.backend._current
    require(raw.raw_base==v and raw.engine_steps==p.step_count and raw.packet_sha256==raw.choice_metadata['packet_sha256']
            and v[5:10]==(20,2,0,4,0) and not p.event,'Wrong elite reward source')
    result=[]
    for j,c in enumerate(raw.choice_metadata['choices']):
        i=322+6*j;r=v[i:i+6];kind,item,level,bundle,tag,active=r;ref=c['source_ref']
        require(c['described'] and c['sim_action']==81+j and c['slot']==ref['public_slot']==j and ref['base_offset']==i
                and ref['container']=='displayed_reward_actions' and c['kind_name']==KINDS.get(kind)
                and c['kind']==kind and c['parameters']==r[1:5] and c['legal']==p.mask146[81+j]==active
                and (active or kind==3) and not bundle and not tag and (kind==1 or not level),'Unidentified elite choice')
        if kind==1:
            ident=c['card_identity']
            require(ident['enum_id']==item-1 and ident['observation_id']==item and level in (0,1)
                    and provider.backend._backend.CARD_IDS[int(item)-1]==ident['native_id'],'Invalid reward card')
        if kind==5:require(item==1 and not v[13],'Unbound green key')
        if kind==2:require(item not in dict(game.relics(v)),'Already held reward')
        result.append(r)
    count=Counter(r[0] for r in result)
    require(result and result[-1]==(6,0,0,0,0,1) and count[1] in (0,3) and count[2]<=2 and count[6]==1
            and all(count[k]<=1 for k in (3,4,5)) and len(set(r[1] for r in result if r[0]==2))==count[2]
            and not any(v[322+6*len(result):706]) and not any(p.mask146[81+len(result):]),'Truncated elite rows')
    return result

def acquired(v,w,item,start,end):
    deck=game.deck(v)
    if item==pickups.PAINT:deck,start=effects.paint(v,start)
    if item==chests.WHET:deck,start=chests.whet(v,start)
    if item!=chests.WHET and item not in pickups.COUNTS and item not in chests.counter and item not in game.DIRECT_HP:return False
    expected=list(v[:112]);inc=game.DIRECT_HP.get(item,0)
    expected[0]+=inc;expected[1]+=inc
    n=2*int(v[23])+32
    if n+2>len(expected):return False
    amount=pickups.COUNTS.get(item,chests.counter.get(item,0))
    expected[n:n+2]=[item,amount];expected[23]+=1
    return v[5:10]==w[5:10] and tuple(expected)==w[:112] and deck==game.deck(w) and start==end

def expected_rows(before, after, selected):
    rel=before[selected];remaining=before[:selected]+before[selected+1:]
    return elite.upgraded_rows(remaining,{rel[1]})==after if rel[0]==2 else remaining==after

class Stars(cards.SpecialLoot):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=self._read()
        counts=Counter(r[0] for r in self.rows);held=dict(game.relics(self.p.base))
        require(STAR in held and held.keys()<=SUPPORTED and 0<len(held)==self.p.base[23]<40
                and counts[1]==3 and counts[2]==2 and counts[4]==1,'Wrong Black Star reward extent')
        self.bundle,self.active,self.memory=None,True,set()
        self._publish()

    def _read(self):
        return rows(self.provider,self.p)

    def _publish(self):
        super()._publish()
        if self.bundle is not None:return
        v=list(self.view.policy.base1761);unknown=list(self.view.policy.unknown_actions)
        env=self.provider.backend._env
        position=int(any(r[0]==4 for r in self.rows))
        for j,r in enumerate(self.rows):
            if r[0] not in (2,5):continue
            kind='relic' if r[0]==2 else 'green';aid=110+position
            self._actions={k+int(aid<=k<170):val for k,val in self._actions.items()}
            self.choices={k+int(aid<=k<170):val for k,val in self.choices.items()}
            at=322+6*position;v[at+6:706]=v[at:700];v[at:at+6]=r;position+=1
            copy=env.clone();wire=81+j;old_rng=effects.reader().streams(copy)[1]
            require(copy.is_valid(wire) and copy.step(wire) and copy.steps==self.p.step_count+1,'Detached elite award')
            w=tuple(copy.observe())
            remaining=[w[x:x+6] for x in range(322,706,6) if w[x]]
            if self._settled(kind,r,self.p.base,w,old_rng,effects.reader().streams(copy)[1]) and expected_rows(self.rows,remaining,j):
                self._actions[aid]=(kind,wire);self.choices[aid]=(kind,j)
            else:unknown.append(aid);v[at+5]=0
        mask=tuple(k in self._actions for k in range(189))
        self.view=Frame(self.token,replace(self.view.policy,base1761=tuple(v),mask189=mask,unknown_actions=tuple(unknown)))

    def _settled(self,kind,r,v,w,start,end):
        if kind=='relic':return acquired(v,w,int(r[1]),start,end)
        wanted=list(v[:112]);wanted[13]=1
        return start==end and w[:112]==tuple(wanted) and game.deck(w)==game.deck(v)

    def step(self,action,*,token):
        op,j=self.choices.get(action,(None,None))
        if op not in ('relic','green'):return super().step(action,token=token)
        require(self.active and token==self.token and self.p==self.provider.peek(),'Expired elite pickup')
        p=self.p;env=self.provider.backend._env;start=effects.reader().streams(env)[1];before=self.rows
        self.active=False;self.p=self.provider.step(81+j)
        require(self.p.step_count==p.step_count+1 and self._settled(op,before[j],p.base,self.p.base,start,effects.reader().streams(env)[1]),
                'Wrong relic or key acquisition')
        self.rows=self._read();require(expected_rows(before,self.rows,j),'Different remaining elite rewards')
        self.active=True;self._publish();return self.view

def install(engine):
    if getattr(engine,'_registered_star_rewards',False):return engine
    engine._registered_star_rewards=True;owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        before=owner._prior;f=old(source);w=source.state.vector
        if not before or f.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return f
        v=before.state.vector
        if (source.engine_steps!=before.engine_steps+1 or v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0)
                or not w[0] or v[3:6]!=w[3:6] or game.deck(v)!=game.deck(w) or list(dict(game.relics(v)))!=list(dict(game.relics(w)))
                or STAR not in v[32:112:2]):return f
        actors=combat.enemy_receipt(engine._source._env,source.engine_steps)
        if not actors or any(x['hp'] or x['escaping'] for x in actors):return f
        try:owner._reward=Stars(owner._provider,owner._delegate)
        except Unsupported:return f
        return old(source)
    owner._capture=capture
    return engine

def project(f,e):
    o=e._inner.delegate._reward
    if not isinstance(o,Stars) or not o.active or o.p!=o.provider.peek() or f.engine_steps!=o.p.step_count:return f
    view=o.frame().policy
    if (f.page in ('COMBAT_REWARD','CARD_REWARD') and not view.unknown_actions
            and set(o._actions)=={a for a,valid in enumerate(f.supported_actions) if valid}):
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
