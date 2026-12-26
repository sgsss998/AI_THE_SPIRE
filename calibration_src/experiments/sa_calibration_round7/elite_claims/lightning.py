"""Bind the original Bottled Lightning skill picker to each physical permanent card."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Unsupported,require,Frame,RewardView
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from silent_env.canonical_choices import ActionBinding
from ..shop_extra.session import LIGHTNING,BOTTLES,CARD_TYPES
from ..linked_loot.bottle import observer,witness,current_deck
from ..elite_loot import session as base
from . import session

PAGE='ELITE_BOTTLE_SKILL'

def install(engine):
    source=engine._source;previous=source._capture
    def capture():
        f=previous();v=f.raw_base;source._elite_skills=()
        if (f.done or v[5:10]!=(20,4,0,4,0) or v[26:29]!=(7,1,0) or set(v[32:112:2])&BOTTLES!={LIGHTNING}
                or f.packet_sha256!=f.choice_metadata['packet_sha256']):return f
        physical=observer().deck(source._env);available=[i for i,c in enumerate(physical) if CARD_TYPES[str(c[0]-1)]=='SKILL' and not c[3]]
        w=witness().describe(source._env);opts=f.choice_metadata['choices']
        if not (w['active'] and w['steps']==f.engine_steps and w['task']==7 and w['selected']==0 and w['required']==1
                and 1<=len(available)==len(opts)==len(w['rows'])<=60):return f
        slots=[]
        for i,(r,(cid,up,j)) in enumerate(zip(opts,w['rows'])):
            if (j not in available or physical[j][:2]!=(cid+1,up) or not r['legal'] or not r['described'] or not f.backend_mask[81+i]
                    or r['slot']!=i or r['sim_action']!=81+i or r['parameters'][:2]!=(cid+1,int(up)) or r['kind_name']!='CARD'
                    or r['source_ref']['container']!='gc.info.toSelectCards.public_grid'):return f
            slots.append((j,i))
        if sorted(j for j,i in slots)!=available or any(81<=b.simulator_id<=144 for b in f.bindings):return f
        source._elite_skills=tuple(sorted(slots,reverse=True))
        source._current=replace(f,bindings=f.bindings+tuple(ActionBinding(110+i,81+i,'elite_bottled_skill',i) for j,i in slots))
        return source._current
    source._capture=capture
    shell=engine._inner;old_sync=shell._sync
    def sync(f):
        z=old_sync(f)
        if (f.page==PAGE and z.page=='GRID_UNVERIFIED' and source._elite_skills and shell._page is None
                and shell.delegate._current is f and f.engine_steps==z.engine_steps):
            shell._current=replace(z,page=PAGE,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=f.action_gaps)
            return shell._current
        return z
    shell._sync=sync;return engine

class Bottle(session.Elite):
    _physical=_local_dependencies(base.EliteLoot._read,DROPS={LIGHTNING})
    def __init__(self,provider,core):
        self.selecting=False
        require(not BOTTLES.intersection(dict(session.game.relics(provider.peek().base))),'Multiple bottled relic pickers')
        super().__init__(provider,core)
    def _publish(self):
        if not self.selecting:return super()._publish()
        choices=self.provider.backend._elite_skills
        require(bool(choices),'Unverified skill identity')
        v=list(self.p.base);v[322:706]=[0]*384;self._actions={}
        for j,(physical,idx) in enumerate(choices):
            v[322+6*j:328+6*j]=self.p.base[322+6*idx:328+6*idx]
            self._actions[110+j]=('slot',81+idx)
        unknown=[]
        for i,p in enumerate(v[17:17+int(v[16])]):
            if p:unknown.append(105+i)
        self.token=uuid4().hex
        self.view=Frame(self.token,RewardView(tuple(v),tuple(i in self._actions for i in range(189)),PAGE,tuple(unknown)))
    def step(self,a,*,token):
        if not self.selecting and a!=self.relic_control:return super().step(a,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek() and a in self._actions,'Expired bottle input')
        before=self.p;v=before.base;self.active=False
        if self.selecting:
            loc,idx=self.provider.backend._elite_skills[a-110];source=self.core._current
            self.core.step(110+idx,frame_id=source.frame_id,action_version=source.action_version)
            actual=observer().deck(self.provider.backend._env)
            self.p=self.provider.peek()
            require([i for i,c in enumerate(actual) if c[3]]==[loc] and self._read()==self.rows,'Bottled another instance or changed items')
            require(self.p.base[16:24]==v[16:24] and self.p.base[32:112]==v[32:112],'Changed the belt or other relics')
            self.selecting=False
        else:
            _,idx=self.choices[a];self.rows=self.rows.copy();self.rows.pop(idx)
            self.p=self.provider.step(81+idx)
            require(self.p.base[26:29]==(7,1,0) and session.game.relics(self.p.base)==session.game.relics(v)+((LIGHTNING,0),)
                    and self.p.base[16:23]==v[16:23],'Failed to open original skill picker')
            self.selecting=True
        require(before.step_count+1==self.p.step_count and self.p.base[:6]==v[:6] and session.game.deck(self.p.base)==session.game.deck(v),
                'Bottle changed an unrelated asset')
        self.active=True;self._publish();return self.view

class BottleMixin(session.EliteMixin):
    def _capture(self,source):
        before=self._prior;owner=self._reward;f=super()._capture(source)
        if isinstance(owner,Bottle) and owner.active and owner.selecting and source.state.vector[6:10]==(4,0,4,0):
            view=owner.frame().policy
            if self._provider.peek()!=owner.p:return f
            vec=list(f.state.vector);vec[:1761]=view.base1761;self._reward=owner
            self._current=replace(f,page=PAGE,state=replace(f.state,vector=tuple(vec)),supported_actions=view.mask189,
                                  policy_mask=view.mask189 if not view.unknown_actions else None,
                                  action_gaps=('unverified_potion_on_elite_skill_picker',) if view.unknown_actions else ())
            return self._current
        if not before or f.page!='REWARD_UNVERIFIED' or self._reward is not None or before.engine_steps+1!=source.engine_steps:return f
        v,w=before.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0) or w[0]<=0 or v[3:6]!=w[3:6]
                or session.game.deck(v)!=session.game.deck(w) or list(dict(session.game.relics(v)))!=list(dict(session.game.relics(w)))):return f
        try:self._reward=Bottle(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)

def project(f,engine):
    v=f.state.vector
    if set(v[32:112:2])&BOTTLES!={LIGHTNING}:return f
    physical=current_deck(engine)
    if len(physical)!=v[22] or any(c[:2]!=v[706+2*j:708+2*j] for j,c in enumerate(physical)):return f
    cells=list(v);loc=[j for j,c in enumerate(physical) if c[3]]
    if len(loc)==1 and CARD_TYPES[str(physical[loc[0]][0]-1)]=='SKILL':cells[3114:3118]=(2,0,loc[0]+1,0)
    if f.page==PAGE:
        rows=engine._source._elite_skills
        cells[2683:2748]=[2,*[203+j for j,i in rows],*[0]*(64-len(rows))]
    return replace(f,state=replace(f.state,vector=tuple(cells)))
