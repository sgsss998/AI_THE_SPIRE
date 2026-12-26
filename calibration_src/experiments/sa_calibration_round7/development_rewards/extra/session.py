"""Verify the three-Fungi event drop and the actual Tiny House upgrade, potion and next act."""
from experiments.reward_ui_adapter.adapter import Exit, Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...advanced_choices import rewards as menus
from ...elite_claims import session as elites
from ...event_results import session as game
from ...combat_rewards.mushroom_reward import FUNGI, MUSHROOM
from ...combat_rewards import session as combat
from ...grids import session as grids
from ...linked_loot.purse import LooterLoot
from ...later_combat_rewards import session as later
from ...shop_range.followup import effects as fx
from ...special_loot.session import rows_for, SpecialLoot

HOUSE = game.relic_id('TINY_HOUSE')

def mushrooms_rows(p, provider):
    v=p.base
    raw=provider.backend._current
    require(not p.event and p.step_count==raw.engine_steps and raw.raw_base==v and v[4:10]==(1,20,2,0,3,0)
            and len(raw.packet_sha256)==64 and raw.packet_sha256==raw.choice_metadata['packet_sha256'], 'Not an event fight reward')
    rows=[]
    for i,d in enumerate(raw.choice_metadata['choices']):
        k=322+6*i
        r=v[k:k+6]
        ref=d['source_ref']
        require(d['described'] and d['slot']==ref['public_slot']==i and ref['container']=='displayed_reward_actions' and ref['base_offset']==k
                and d['sim_action']==81+i and d['parameters']==r[1:5] and d['kind']==r[0]
                and d['kind_name']=={1:'CARD',2:'RELIC',3:'POTION',4:'GOLD',6:'SKIP'}.get(r[0])
                and r[3:5]==(0,0) and d['legal']==p.mask146[81+i]==r[5] and (r[0]==3 or r[5]) and (r[0]==1 or not r[2]),
                'Unknown mushroom reward coordinate')
        if r[0]==1:
            ident=d['card_identity']
            require(ident['observation_id']==r[1] and ident['enum_id']==r[1]-1 and
                    ident['native_id']==provider.backend._backend.CARD_IDS[int(r[1])-1] and r[2] in (0,1),'Unbound card')
        if r[0]==2:require(r[1]==MUSHROOM,'Unexpected event relic')
        rows.append(r)
    require(rows and rows[-1]==(6,0,0,0,0,1) and not any(v[k+6:706]) and not any(p.mask146[81+len(rows):])
            and all(sum(r[0]==t for r in rows)<=1 for t in (2,3,4,6)), 'Duplicate or missing event reward')
    return rows

class Mushroom(elites.Elite):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek()
        v=self.p.base
        held=set(dict(game.relics(v)))
        require(held-{combat.CERAMIC}<=later.KNOWN and not held&(later.SCOPE_EXCEPTIONS-{combat.CERAMIC}), 'Untested reward modifiers')
        self.rows=self._read()
        kinds=[r[0] for r in self.rows]
        width=max(1,3+int(later.Q in held)-2*int(combat.BUSTED in held))
        require(kinds.count(1)==width and kinds.count(2)==kinds.count(4)==1 and 20<=next(r[1] for r in self.rows if r[0]==4)<=30,
                'Wrong mushroom fight reward count or purse')
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()
    def _read(self):
        rows=mushrooms_rows(self.p,self.provider)
        require(rows==elites.upgraded_rows(rows,dict(game.relics(self.p.base))),'Displayed card upgrade changed')
        return rows
    def step(self,a,*,token):
        if self.choices.get(a,(None,None))[0]=='card' and combat.CERAMIC in dict(game.relics(self.p.base)):
            return LooterLoot.step(self,a,token=token)
        return super().step(a,token=token)

def house_payload(provider,v,state):
    rng=fx.Sequence(state)
    rand=(rng.next()^fx.MULT)&fx.JAVA_MASK
    cards=list(game.deck(v))
    ids=provider.backend._backend.CARD_IDS
    require(all(ids[c-1] in grids.KNOWN_CARDS and up in (0,1) for c,up in cards),'Unknown upgradeable card')
    slots=[j for j,(c,up) in enumerate(cards) if ids[c-1] in grids.UPGRADE and not up]
    for count in range(len(slots),1,-1):
        while True:
            rand=(rand*fx.MULT+11)&fx.JAVA_MASK
            bits=rand>>17
            if not count&(count-1):
                pick=count*bits>>31
                break
            pick=bits%count
            if bits-pick+count-1<1<<31:break
        slots[count-1],slots[pick]=slots[pick],slots[count-1]
    if slots:
        j=slots[0]
        cards[j]=(cards[j][0],1)
    potion=fx.POOL[rng.integer(len(fx.POOL))]['wire']
    return tuple(cards),potion,rng.state()

class House(SpecialLoot):
    def __init__(self,provider,core,previous,state):
        self.provider,self.core,self.p=provider,core,provider.peek()
        v,w=previous,self.p.base
        ids=dict(game.relics(v))
        require(later.eligible(v) and not {game.relic_id(n) for n in ('MARK_OF_THE_BLOOM','MAGIC_FLOWER','BLOODY_IDOL')}&set(ids),
                'Unsupported Tiny House modifiers')
        cards,potion,rng=house_payload(provider,v,state)
        require(w[:3]==(v[0]+5,v[1]+5,v[2]) and w[3:6]==v[3:6] and w[10:23]==v[10:23] and w[24:26]==v[24:26]
                and game.relics(w)==game.relics(v)+((HOUSE,0),) and game.deck(w)==cards
                and fx.reader().streams(provider.backend._env)[1]==rng,'Wrong Tiny House upgrade, health or random calls')
        self.rows=self._read()
        expected=max(1,3+int(later.Q in ids)-2*int(combat.BUSTED in ids))
        require([r[1] for r in self.rows if r[0]==4]==[50] and [r[1] for r in self.rows if r[0]==3]==[potion]
                and [r[3] for r in self.rows if r[0]==1]==[0]*expected and len(self.rows)==expected+3,'Unverified Tiny House contents')
        later.check_all(provider,self.rows,False)
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()
    def _read(self):
        return rows_for(self.p,self.provider,rooms=(8,))
    def step(self,a,*,token):
        if self.choices.get(a,(None,None))[0]!='proceed':return super().step(a,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Expired Tiny House exit')
        prev=self.p
        self.active=False
        self.p=self.provider.step(self._actions[a][1])
        v,w=prev.base,self.p.base
        hp=v[0]+(3*int(v[1]-v[0])+2)//4
        require(self.p.step_count==prev.step_count+1 and w[:6]==(hp,v[1],v[2],v[3],v[4]+1,v[5]) and w[6:10]==(5,0,8,0)
                and v[12:15]==w[12:15] and v[16:24]==w[16:24] and game.relics(v)==game.relics(w) and game.deck(v)==game.deck(w),
                'Unclaimed rewards or A20 act transition healing changed')
        return Exit()

def install(engine):
    owner=engine._inner.delegate
    previous=owner._capture
    prior_house=None
    def capture(source):
        nonlocal prior_house
        old=owner._prior
        w=source.state.vector
        if w[5:10]==(20,3,0,8,0) and w[4] in (1,2) and any(w[j:j+2]==(2,HOUSE) for j in range(322,340,6)):
            prior_house=(source.engine_steps,w,fx.reader().streams(owner._provider.backend._env)[1])
        frame=previous(source)
        if not old or old.engine_steps+1!=source.engine_steps or source.done or owner._reward is not None or frame.page!='REWARD_UNVERIFIED':
            return frame
        v=old.state.vector
        try:
            if (w[5:10]==(20,2,0,8,0) and prior_house and prior_house[0]==old.engine_steps and v[:112]==prior_house[1][:112]):
                owner._reward=House(owner._provider,owner._delegate,prior_house[1],prior_house[2])
            elif (v[4:10]==(1,20,9,1,3,0) and w[4:10]==(1,20,2,0,3,0) and v[3]==w[3] and w[0]>0
                    and [v[i] for i in range(993,1253,52) if v[i]]==[FUNGI]*3 and game.deck(v)==game.deck(w)
                    and list(dict(game.relics(v)))==list(dict(game.relics(w)))):
                owner._reward=Mushroom(owner._provider,owner._delegate)
            else:return frame
        except Unsupported:
            return frame
        return previous(source)
    owner._capture=capture
    return engine

extra_rights=_local_dependencies(menus.project,SOURCES=menus.SOURCES+(House,))
def project(f,e):
    return extra_rights(elites.project(f,e),e)
