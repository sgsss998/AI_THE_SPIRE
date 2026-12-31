"""Bind the Designer's four physical buttons to their actual service, and pay for a single upgrade."""
from dataclasses import replace
from ...grids import session as grid

EVENT=grid.EVENT['DESIGNER_IN_SPIRE']

def menu(frame,engine):
    if not frame or frame.done or frame.page!='DELEGATED':return ()
    raw=engine._raw;v=frame.state.vector
    if (raw is not engine._source._current or not grid.bound(raw) or raw.engine_steps!=frame.engine_steps
            or v[4] not in (2,3) or v[5:10]!=(20,1,0,3,EVENT) or raw.raw_base[6:10]!=v[6:10]):return ()
    pairs=sorted((b.policy_id,b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='choose_event_option')
    if len(pairs)!=4 or [b[0] for b in pairs]!=[110,111,112,113]:return ()
    variants=tuple(b[1] for b in pairs)
    if variants[0] not in (0,1) or variants[1] not in (2,3) or variants[2:]!=(4,5):return ()
    if any(sim!=81+j or not frame.supported_actions[a] or not raw.backend_mask[sim] or
           v[322+6*j:328+6*j]!=(8,j,0,0,0,1) for a,j,sim in pairs):return ()
    return variants

def project(f,e):
    choices=menu(f,e)
    if not choices:return f
    v=list(f.state.vector);v[322:358]=[n for j in choices for n in (8,j,0,0,0,1)]+[0]*12
    return replace(f,state=replace(f.state,vector=tuple(v)))

def upgrade_slots(e,f,raw,cards):
    v=f.state.vector
    if (raw is not e._raw or raw is not e._source._current or not grid.bound(raw) or f.page!='GRID_UNVERIFIED'
            or raw.engine_steps!=f.engine_steps or v[26:29]!=(3,1,0) or grid.current_deck(e)!=cards):return ()
    names=e._source._backend.CARD_IDS
    if any(names[c[0]-1] not in grid.KNOWN_CARDS or c[1] not in (0,1) for c in cards):return ()
    slots=tuple(i for i,c in enumerate(cards) if names[c[0]-1] in grid.UPGRADE and not c[1])
    live=grid.witness().describe(e._source._env);wire=raw.choice_metadata['choices']
    if (not 0<len(slots)<=64 or len(slots)!=len(wire) or live['steps']!=f.engine_steps or not live['active']
            or (live['task'],live['required'],live['selected'])!=(3,1,0)
            or live['rows']!=[(cards[j][0]-1,False,j) for j in slots]):return ()
    if any((item['sim_action'],item['slot'],item['legal'],item['kind_name'])!=(81+i,i,True,'CARD')
           or not raw.backend_mask[81+i] or v[322+6*i:328+6*i]!=(1,cards[j][0],0,0,0,1)
           or item['source_ref']['container']!='gc.info.toSelectCards.public_grid'
           or item['source_ref']['public_slot']!=i for i,(j,item) in enumerate(zip(slots,wire))):return ()
    return slots

def install(e):
    previous=e.step
    def step(a,*,frame_id,action_version):
        with e._lock:
            before=e._current
            g=getattr(e,'_r7_picker',None)
            if before and before.page.startswith(grid.PREFIX) and g and g.label=='DESIGNER_IN_SPIRE' and g.mapped is None:
                if before.frame_id!=frame_id or e._raw is not g.raw or g.raw.engine_steps!=e._source._env.steps:
                    raise grid.StaleFrameError('The paid upgrade decision expired')
                if action_version!=grid.POLICY_VERSION:raise grid.InterfaceMismatch('Unknown Designer control version')
                if not isinstance(a,grid.Integral) or isinstance(a,bool) or not 0<=a<grid.ACTION_COUNT or not before.supported_actions[a]:
                    raise grid.UnverifiedSemanticsError('Unavailable Designer card')
                grid.require(upgrade_slots(e,g.base,g.raw,g.cards)==g.positions,'The upgrade candidates changed')
                if g.selected is not None and a==172:return e._r7_grid_commit(g)
                g.selected=None if a==173 else grid.choice_slot(a)
                return e._r7_grid_list(g)
            choices=menu(before,e) if a==110 else ()
            cards=grid.current_deck(e) if choices and choices[0]==0 else None
            after=previous(a,frame_id=frame_id,action_version=action_version)
            if cards is None or after.page!='GRID_UNVERIFIED':return after
            v,w=before.state.vector,after.state.vector
            if (any(v[17:22]) or w[:6]!=(*v[:2],v[2]-50,*v[3:6]) or w[12:26]!=v[12:26] or w[32:322]!=v[32:322]
                    or grid.current_deck(e)!=cards or after.engine_steps!=before.engine_steps+1):return after
            slots=upgrade_slots(e,after,e._raw,cards)
            if not slots:return after
            g=grid.Picker(3,'DESIGNER_IN_SPIRE',before,after,e._raw,cards,slots,tuple(range(len(slots))))
            e._r7_picker=g;return e._r7_grid_list(g)
    e.step=step
    return e
