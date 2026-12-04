"""Bind the original event's single reward relic after a verified Dead Adventurer ambush."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import session as star
from ...development_rewards.encounters import session as combat
from ...event_results import session as game
from ...special_loot import session as cards
from ...reward_carry import session as carry
from ..discovery_mechanics.elite_bowl import BOWL, OPTION

PASSIVE={game.relic_id(k) for k in ('BLUE_CANDLE','TINGSHA','PANTOGRAPH','SNECKO_SKULL','SHURIKEN','MUMMIFIED_HAND','SINGING_BOWL')}
PEN=game.relic_id('PEN_NIB')
HELD={game.relic_id(k) for k in ('RING_OF_THE_SNAKE','SNECKO_EYE','TINY_HOUSE','MOLTEN_EGG','NEOWS_LAMENT','BLUE_CANDLE',
                                  'HAPPY_FLOWER','PAPER_KRANE','AKABEKO','COFFEE_DRIPPER','MUMMIFIED_HAND','GINGER','ODDLY_SMOOTH_STONE','PEN_NIB')}

def acquired(before,after,item,start,end):
    if item not in PASSIVE|{PEN}:return False
    n=int(before[23]);expected=list(before[:112])
    if not 0<n<40 or item in dict(game.relics(before)):return False
    expected[32+n*2:34+n*2]=[item,int(item==PEN)];expected[23]+=1
    return tuple(expected)==after[:112] and start==end and game.deck(after)==game.deck(before)

def expected_rows(old,new,selected):
    r=old[selected]
    if r[:2]!=(2,BOWL):return star.expected_rows(old,new,selected)
    remain=old[:selected]+old[selected+1:]
    return new==remain+([OPTION] if any(x[0]==1 for x in remain) else [])

class Ambush(star.Stars):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=self._read()
        v=self.p.base;q=[r[0] for r in self.rows];held=dict(game.relics(v))
        require(held.keys()<=HELD and len(held)==v[23] and q.count(1)==3 and q.count(2)==q.count(4)==q.count(6)==1
                and q.count(3)<=1 and all(r[1] in PASSIVE|{PEN} for r in self.rows if r[0]==2),'Unknown event reward modifier')
        self.bundle,self.active,self.memory=None,True,set()
        self._publish()
    def _read(self):
        p=self.p
        if not any(p.base[j]==14 for j in range(322,706,6)):
            return combat.physical(self.provider,p)
        raw=self.provider.backend._current;v=p.base
        require(v[5:10]==(20,2,0,3,0) and BOWL in v[32:112:2] and not p.event and raw.engine_steps==p.step_count
                and raw.raw_base==v and raw.packet_sha256==raw.choice_metadata['packet_sha256'],'Wrong event bowl source')
        rows=[]
        for j,d in enumerate(raw.choice_metadata['choices']):
            i=322+6*j;r=v[i:i+6];k,x,u,g,n,valid=r;ref=d['source_ref']
            require(d['described'] and ref['container']=='displayed_reward_actions' and ref['base_offset']==i and ref['public_slot']==d['slot']==j
                    and p.mask146[81+j]==valid==d['legal'] and d['kind']==k and d['sim_action']==81+j and d['parameters']==r[1:5]
                    and d['kind_name']=={1:'CARD',3:'POTION',4:'GOLD',6:'SKIP',14:'SINGING_BOWL'}.get(k)
                    and g==n==0 and (k==3 or valid) and (u in (0,1) if k==1 else u==0),'Ambiguous event bowl action')
            if k==1:
                card=d['card_identity'];require(card['enum_id']==x-1 and card['observation_id']==x
                   and card['native_id']==self.provider.backend._backend.CARD_IDS[int(x)-1],'Wrong event bowl card')
            rows.append(r)
        require(rows[-2:]==[(6,0,0,0,0,1),OPTION] and sum(r[0]==1 for r in rows)==3 and sum(r[0]==14 for r in rows)==1
                and not any(p.mask146[81+len(rows):]) and not any(v[322+6*len(rows):706]),'Unbound event bowl')
        return rows
    _publish=bind(star.Stars._publish,expected_rows=expected_rows)
    step=bind(star.Stars.step,expected_rows=expected_rows)
    def _settled(self,kind,row,v,w,start,end):
        return kind=='relic' and acquired(v,w,int(row[1]),start,end)

def install(engine):
    if getattr(engine,'_registered_dead_adventurer',False):return engine
    owner=engine._inner.delegate;previous=owner._capture;engine._registered_dead_adventurer=True
    def capture(source):
        before=owner._prior;f=previous(source);w=source.state.vector
        if not before or owner._reward is not None or f.page!='REWARD_UNVERIFIED' or source.done:return f
        v=before.state.vector
        if (v[5:10]!=(20,9,1,3,0) or w[5:10]!=(20,2,0,3,0) or not w[0] or v[3:6]!=w[3:6]
                or source.engine_steps!=before.engine_steps+1 or game.deck(v)!=game.deck(w)
                or list(dict(game.relics(v)))!=list(dict(game.relics(w))) or getattr(owner,'_carry_event',None)!=(v[3],carry.DEAD)):return f
        enemies=combat.enemy_receipt(engine._source._env,source.engine_steps)
        if [m['id'] for m in enemies] not in (['SENTRY']*3,['GREMLIN_NOB']) or any(m['hp'] or m['escaping'] for m in enemies):return f
        try:owner._reward=Ambush(owner._provider,owner._delegate)
        except Unsupported:return f
        return previous(source)
    owner._capture=capture
    return engine

project=bind(star.project,Stars=Ambush)
