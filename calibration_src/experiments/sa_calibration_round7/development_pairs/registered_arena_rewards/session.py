"""Project Colosseum's second battle with separate native relic positions and the single Crown card."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame,Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import session as star
from ..registered_bandit_mask_loot.source import EVENT

game=star.game
HELD={game.relic_id(k) for k in ('BUSTED_CROWN','ORICHALCUM','JUZU_BRACELET','DREAM_CATCHER','HOVERING_KITE')}
GIFTS=tuple(game.relic_id(k) for k in ('GAMBLING_CHIP','STRIKE_DUMMY'))

class Arena(star.Stars):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read()
        require([r[0] for r in self.rows]==[4,1,2,2,6] and self.rows[0][1]==100 and
                tuple(r[1] for r in self.rows if r[0]==2)==GIFTS,'Unverified Colosseum reward contents')
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()
    def _read(self):
        p=self.p;raw=self.provider.backend._current;v=p.base
        require(raw.raw_base==v and raw.engine_steps==p.step_count and raw.packet_sha256==raw.choice_metadata['packet_sha256']
                and v[5:10]==(20,2,0,3,0) and not p.event,'Detached Colosseum reward source')
        rows=[]
        for j,c in enumerate(raw.choice_metadata['choices']):
            at=322+6*j;r=v[at:at+6];kind,item,rank,bundle,tag,on=r;ref=c['source_ref']
            require(c['slot']==ref['public_slot']==j and ref['base_offset']==at and ref['container']=='displayed_reward_actions'
                and c['sim_action']==81+j and c['described'] and c['kind_name']==star.KINDS.get(kind)
                and c['kind']==kind and c['parameters']==r[1:5] and c['legal']==p.mask146[81+j]==on==1
                and not bundle and not tag and (not rank or kind==1 and rank==1),'Different arena reward object')
            if kind==1:
                cid=c['card_identity']
                require(cid['enum_id']==item-1 and cid['observation_id']==item and
                        self.provider.backend._backend.CARD_IDS[int(item)-1]==cid['native_id'],'Arena card identity mismatch')
            if kind==2:require(item in GIFTS and item not in dict(game.relics(v)),'Unverified arena relic')
            rows.append(r)
        require(rows and rows[-1]==(6,0,0,0,0,1) and not any(v[322+6*len(rows):706])
                and not any(p.mask146[81+len(rows):]),'Arena menu extends beyond its physical choices')
        return rows

    def _settled(self,kind,row,v,w,start,end):
        if kind!='relic' or row[1] not in GIFTS:return False
        expected=list(v[:112]);pos=32+2*int(v[23]);expected[23]+=1;expected[pos:pos+2]=[row[1],0]
        return tuple(expected)==w[:112] and game.deck(v)==game.deck(w) and start==end

    def _publish(self):
        super()._publish()
        if self.bundle is not None:return
        menu=[a for a in sorted(self.choices) if 110<=a<170]
        order=sorted(menu,key=lambda a:{'relic':0,'gold':1,'open':2}[self.choices[a][0]])
        if menu==order:return
        vector=list(self.view.policy.base1761);old=tuple(vector)
        wires=self._actions.copy();choices=self.choices.copy()
        for new,was in zip(menu,order):
            k=322+(new-110)*6;j=322+(was-110)*6
            vector[k:k+6]=old[j:j+6]
            self._actions[new],self.choices[new]=wires[was],choices[was]
        self.view=Frame(self.token,replace(self.view.policy,base1761=tuple(vector)))

def install(engine):
    if getattr(engine,'_registered_colosseum_crown',False):return engine
    engine._registered_colosseum_crown=True;owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        before=owner._prior;frame=previous(source)
        if not before or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return frame
        v,w=before.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,3,0) or w[5:10]!=(20,2,0,3,0) or v[:6]!=w[:6] or w[4]!=2 or w[0]<=0
            or set(dict(game.relics(v)))!=HELD or game.relics(v)!=game.relics(w) or game.deck(v)!=game.deck(w)
            or getattr(owner,'_carry_event',None)!=(v[3],EVENT['COLOSSEUM']) or source.engine_steps!=before.engine_steps+1):return frame
        actors=star.combat.enemy_receipt(engine._source._env,source.engine_steps)
        if [(a['id'],a['hp'],bool(a['escaping'])) for a in actors]!=[('TASKMASTER',0,False),('GREMLIN_NOB',0,False)]:return frame
        try:reward=Arena(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=reward
        return previous(source)
    owner._capture=capture
    return engine
project=bind(star.project,Stars=Arena)
