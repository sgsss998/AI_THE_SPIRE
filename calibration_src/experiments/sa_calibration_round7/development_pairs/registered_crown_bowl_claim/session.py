"""Bind a newly acquired Singing Bowl to the single pending card reward under Busted Crown."""
from experiments.reward_ui_adapter.adapter import Unsupported,require
from ..discovery_mechanics.elite_bowl import Bowl,BOWL,OPTION
from ...elite_claims import session as elite

PARTY=frozenset(elite.game.relic_id(x) for x in ('BUSTED_CROWN','FROZEN_EGG','KUNAI'))

class CrownBowl(Bowl):
    def _physical(self):
        p=self.p;v=p.base
        if BOWL not in dict(elite.game.relics(v)) or not any(v[k]==1 for k in range(322,706,6)):
            return elite.Elite._physical(self)
        raw=self.provider.backend._current
        require(raw.step_count==p.step_count if hasattr(raw,'step_count') else raw.engine_steps==p.step_count,'Stale elite frame')
        require(raw.raw_base==v and not p.event and v[5:10]==(20,2,0,4,0)
                and raw.packet_sha256==raw.choice_metadata['packet_sha256'],'Wrong elite reward packet')
        rows=[]
        kinds={1:'CARD',4:'GOLD',6:'SKIP',14:'SINGING_BOWL'}
        for i,d in enumerate(raw.choice_metadata['choices']):
            k=322+6*i;r=v[k:k+6];ref=d['source_ref']
            require(d['described'] and d['legal'] and ref['container']=='displayed_reward_actions' and
                    ref['public_slot']==i==d['slot'] and ref['base_offset']==k and d['kind']==r[0] and
                    d['kind_name']==kinds.get(r[0]) and d['parameters']==r[1:5] and d['sim_action']==81+i and
                    p.mask146[81+i]==r[5]==1 and r[3:5]==(0,0),'Unbound Crown reward choice')
            if r[0]==1:
                c=d['card_identity'];idx=int(r[1])-1
                require(c['observation_id']==r[1] and c['enum_id']==idx and r[2] in (0,1)
                        and c['native_id']==self.provider.backend._backend.CARD_IDS[idx],'Card face differs')
            if r[0]==4:require(r[1]>0 and not r[2],'Wrong gold bag')
            rows.append(r)
        require([int(r[0]) for r in rows] in ([1,6,14],[4,1,6,14]) and rows[-2:]==[(6,0,0,0,0,1),OPTION]
                and not any(v[322+len(rows)*6:706]) and not any(p.mask146[81+len(rows):]),'Wrong single-card alternatives')
        return rows

def install(engine):
    if getattr(engine,'_crown_bowl_active',False):return engine
    holder=engine._inner.delegate;previous=holder._capture
    def capture(source):
        frame=previous(source);old=holder._reward
        if frame.page!='COMBAT_REWARD' or type(old) is not elite.Elite or not old.active or old.bundle is not None:return frame
        if old.provider.peek()!=old.p or frozenset(dict(elite.game.relics(old.p.base)))!=PARTY:return frame
        if [r[0] for r in old.rows] not in ([1,2,6],[4,1,2,6]) or not any(r[:2]==(2,BOWL) for r in old.rows):return frame
        new=object.__new__(CrownBowl);new.__dict__.update(vars(old))
        try:
            if new._read()!=old.rows:return frame
            new._publish()
        except Unsupported:return frame
        if new.frame().policy!=old.frame().policy or new.choices!=old.choices or new._actions!=old._actions:return frame
        holder._reward=new
        return previous(source)
    holder._capture=capture;engine._crown_bowl_active=True
    return engine

def project(frame,engine):return frame
