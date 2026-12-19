"""Expose Singing Bowl alongside the separate elite relic, and verify Choker's victory reset."""
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import session as star

game=star.game
rid=game.relic_id
CHOKER=rid('VELVET_CHOKER')
SNECKO=frozenset(map(rid,('SNECKO_EYE','SINGING_BOWL')))
CRANE=frozenset(map(rid,('VELVET_CHOKER','SINGING_BOWL','OLD_COIN','PAPER_KRANE')))
DOME=frozenset(map(rid,('RUNIC_DOME','SINGING_BOWL','MUMMIFIED_HAND')))
DROPS={SNECKO:rid('HAPPY_FLOWER'),CRANE:rid('LIZARD_TAIL'),DOME:rid('SUNDIAL')}
ENEMIES={SNECKO:['SENTRY']*3,CRANE:['GREMLIN_NOB'],DOME:['LAGAVULIN']}
KINDS={k:star.KINDS[k] for k in (1,2,3,4,6)} | {14:'SINGING_BOWL'}

def physical(provider,p):
    v=p.base;raw=provider.backend._current
    require(raw.raw_base==v and raw.engine_steps==p.step_count and not p.event and v[5:10]==(20,2,0,4,0)
        and raw.packet_sha256==raw.choice_metadata['packet_sha256'],'Unbound elite source')
    out=[]
    for j,choice in enumerate(raw.choice_metadata['choices']):
        at=322+6*j
        r=v[at:at+6];kind,item,rank,bundle,tag,on=r;ref=choice['source_ref']
        require(choice['slot']==ref['public_slot']==j and ref['base_offset']==at and ref['container']=='displayed_reward_actions'
            and choice['sim_action']==81+j and choice['described'] and choice['kind']==kind and choice['kind_name']==KINDS.get(kind)
            and choice['parameters']==r[1:5] and choice['legal']==p.mask146[81+j]==on and not bundle and not tag
            and (on or kind==3) and (not rank or kind==1 and rank==1),'Unbound elite reward row')
        if kind==1:
            identity=choice['card_identity']
            require(identity['observation_id']==item and identity['enum_id']==item-1 and provider.backend._backend.CARD_IDS[int(item)-1]==identity['native_id'],'Invalid card identity')
        if kind==2:require(item in DROPS.values() and item not in dict(game.relics(v)),'Unresolved elite relic')
        if kind in (6,14):require(not item,'Unresolved alternative action')
        out.append(r)
    kinds=[row[0] for row in out]
    require(kinds==sorted(kinds,key=(4,1,2,3,6,14).index) and kinds.count(1) in (0,3) and kinds.count(14)==bool(kinds.count(1))
        and kinds.count(6)==1 and all(kinds.count(k)<=1 for k in (2,3,4))
        and not any(v[322+6*len(out):706]) and not any(p.mask146[81+len(out):]),'Wrong elite reward count or order')
    return out

class EliteBowl(star.Stars):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=self._read()
        party=frozenset(dict(game.relics(self.p.base)))
        require(party in DROPS and sum(r[0]==4 for r in self.rows)==1 and sum(r[0]==1 for r in self.rows)==3
            and [r[1] for r in self.rows if r[0]==2]==[DROPS[party]],'Unproven elite party or reward')
        self.bundle,self.active,self.memory=None,True,set()
        self._publish()
    def _read(self):return physical(self.provider,self.p)

def install(engine):
    if getattr(engine,'_registered_singing_elite',False):return engine
    engine._registered_singing_elite=True;owner=engine._inner.delegate;parent=owner._capture
    def capture(source):
        before=owner._prior;frame=parent(source)
        if not before or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return frame
        v,w=before.state.vector,source.state.vector
        held=game.relics(v);party=frozenset(dict(held));after=game.relics(w)
        expected=tuple((k,0 if k==CHOKER else n) for k,n in held)
        if (party not in DROPS or expected!=after or w[0]<=0 or v[:6]!=w[:6] or game.deck(v)!=game.deck(w)
            or v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0) or before.engine_steps+1!=source.engine_steps):return frame
        actors=star.combat.enemy_receipt(engine._source._env,source.engine_steps)
        names=ENEMIES[party]
        if [a['id'] for a in actors]!=names or any(a['hp'] or a['escaping'] for a in actors):return frame
        try:reward=EliteBowl(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=reward
        return parent(source)
    owner._capture=capture
    return engine
project=bind(star.project,Stars=EliteBowl)
