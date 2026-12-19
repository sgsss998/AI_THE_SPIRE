"""Preserve the physical parent of a hallway slime and settle the boss's poison tick under Shackled."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ..combat_edges.last_stops.poison_split import session as poison
from ..combat_edges.last_stops.poison_split import descendants
from ..deep_state.gremlin_leader.session import target_id
from ..dome import descendants as layout

boss=poison.base
ordinary=poison.ordinary
ORDER=(0,-1,1)

def attach(owner):
    layer=owner
    while not isinstance(layer,ordinary.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing physical combat session')
    pages=layer.pages
    if pages._source is not None or getattr(pages,'_shackled_slime',False):raise InterfaceMismatch('Install once before reset')
    previous=pages._publish
    def publish(f):
        before=pages._source
        a=getattr(pages,'_last_action',None)
        result=previous(f)
        if not before or a!=170 or getattr(pages,'_split_boss_row',None) or f.done:return result
        v=before.state.vector
        strength=ordinary.STATUS['STRENGTH'];shackled=ordinary.STATUS['SHACKLED']
        row=boss.ROWS(v)[0]
        if row[0]!=boss.PARENT or not (row[shackled]>0 and row[strength]==-row[shackled]):return result
        undecorated=list(v);undecorated[993+strength]=undecorated[993+shackled]=0
        mark=poison.receipt(replace(before,state=replace(before.state,vector=tuple(undecorated))),f,a)
        if not mark:return result
        e=pages._backing;env=e._source._env;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=f.state.vector[993:1253]:return result
        witness=ordinary.r3.ordinary.observer().inspect(env)
        actors=witness['rows'];hp=row[1]-row[poison.POISON]
        if (witness['physical_order']!=[0,-1,2] or witness['input']!=1 or witness['steps']!=f.engine_steps
                or witness['alive']!=2 or not witness['in_battle'] or not witness['undecided'] or witness['over']
                or any(witness[k] for k in ('card_queue','queue','end_queued','turn_ended','has_horn','has_specimen'))
                or [m['id'] for m in actors]!=['SPIKE_SLIME_L','INVALID = 0','ACID_SLIME_L']
                or [(m['hp'],m['max'],m['targetable']) for m in actors]!=[(hp,hp,True),(0,0,False),(hp,hp,True)]
                or any(m[k] for m in actors for k in ('block','powers','half_dead','escaping','will_escape'))
                or f.policy_mask!=f.supported_actions or f.action_gaps or not ordinary.checked_bindings(f,raw,env,{1},False)):
            return result
        values=list(result.state.vector);values[1045:1097]=mark[1]
        pages._split_boss_row=mark;pages.phase=ordinary.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),supported_actions=f.supported_actions,
                               policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._shackled_slime=True;pages._publish=publish
    return owner


class Hallway(descendants.NativeRows):
    def __init__(self,owner,engine):
        super().__init__(owner,engine)
        self.parent=None

    def reset(self,*args,**kwargs):
        self.parent=self._latest=None
        return super().reset(*args,**kwargs)

    def reset_fixture(self,*args,**kwargs):
        self.parent=self._latest=None
        return super().reset_fixture(*args,**kwargs)

    def from_storage(self,aid):
        convert=getattr(self.delegate,'from_storage',None)
        public=convert(aid) if convert else aid
        if self._reverse is None or public is None:return public
        return next((j for j,k in self._reverse.items() if k==public),None)

    def real_action_mask(self,*,frame_id):
        if self._reverse is None:return self.delegate.real_action_mask(frame_id=frame_id)
        if self._latest.frame_id!=frame_id:raise descendants.StaleFrameError('Expired ordinary slime target')
        return self._latest.policy_mask

    def _project(self,f):
        before=self._latest
        self._latest=f;self._reverse=None
        v=f.state.vector
        if f.done or v[5:9]!=(20,9,1,5) or not before or before.state.vector[3:9]!=v[3:9] or layout.DOME in v[32:112:2]:
            self.parent=None;return f
        rows=boss.ROWS(v);types=tuple(r[0] for r in rows)
        if types not in [(medium,medium,0,0,0) for medium in layout.MEDIUM] or v[1770]!=2:
            self.parent=None;return f
        env=self.engine._source._env;raw=self.engine._raw
        if raw is not self.engine._source._current or raw.engine_steps!=f.engine_steps:return f
        w=ordinary.r3.ordinary.observer().inspect(env)
        if (w['steps']!=f.engine_steps or w['physical_order']!=list(ORDER) or len(w['rows'])!=2 or
                any((m['hp'],m['max'],m['block'],m['targetable'])!=(*r[1:4],bool(r[6])) or
                    m['escaping'] or m['will_escape'] or m['half_dead'] for m,r in zip(w['rows'],rows[:2]))):
            self.parent=None;return f
        if self.parent is None:
            old=boss.ROWS(before.state.vector);parent=old[0];side=layout.MEDIUM.index(types[0])
            hp=parent[1]-parent[poison.POISON]
            if (any(z[0] for z in old[1:]) or parent[0]!=layout.LARGE[side] or parent[7]!=boss.SPLIT_INTENT
                    or not 0<hp<=parent[2]//2 or rows[0][1:3]!=rows[1][1:3] or rows[0][1:3]!=(hp,hp)
                    or f.engine_steps!=before.engine_steps+1 or v[902]!=before.state.vector[902]+1):
                return f
            self.parent=(parent[0],0,parent[2],0,1,0,0,0,0,0,*([0]*42))
        ordered=[rows[0],self.parent,rows[1],rows[2],rows[3]]
        values=list(v);values[993:1253]=[x for row in ordered for x in row];values[1770]=3
        mapping={target_id(i,ORDER):i for i,b in enumerate(f.supported_actions) if b}
        if None in mapping or len(mapping)!=sum(f.supported_actions):raise InterfaceMismatch('Unbound hallway slime position')
        self._reverse=mapping
        bits=tuple(i in mapping for i in range(len(f.supported_actions)))
        self._latest=replace(f,state=replace(f.state,vector=tuple(values)),supported_actions=bits,
                             policy_mask=None if f.policy_mask is None else bits)
        return self._latest
