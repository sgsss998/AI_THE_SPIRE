"""Bind every original deck occurrence in mixed green/curse Astrolabe grids and verify the receipt."""
from experiments.neow_transform_two193.random_audit import load_pools
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...boss_victory import astrolabe as old
from ...deep_events.augmenter.session import POOL,Sequence
from ...deep_events.wheel_relics.session import words
from ...opening_edges.shrine.session import observer
from ...event_results.session import relics,OMAMORI
from ...grids.session import DOLL
from . import kernel
CURSES=tuple(load_pools()[0]['curse'])
mixed_open=bind(old.opened,GREEN=old.GREEN.union(CURSES))

def expected(names,stream):
    rng=Sequence(stream);result=[]
    for name in names:
        curse=name in CURSES
        pool=CURSES if curse else POOL
        choices=[target for target in pool if target!=name]
        result.append((choices[rng.integer(len(choices))],int(not curse)))
    return result,rng.state()

def attach(engine):
    if getattr(engine,'_mixed_astro_installed',False):return engine
    kernel.install(engine)
    previous=engine.step;give=engine._give_boss_cards
    def step(action_id,*,frame_id,action_version):
        with engine._lock:
            before=engine._current
            result=previous(action_id,frame_id=frame_id,action_version=action_version)
            if result.page!='GRID_UNVERIFIED' or before is None or before.page!=old.PICKER:return result
            grid=mixed_open(engine,before,result,action_id)
            if grid is None:return result
            names=engine._source._backend.CARD_IDS
            if not any(names[c[0]-1] in CURSES for c in grid.deck):return result
            items=dict(relics(result.state.vector))
            if items.get(OMAMORI,0)>1 or DOLL in items or any(c[3] for c in grid.deck):return result
            if result.state.vector[1]<=3*sum(names[c[0]-1]=='Parasite' for c in grid.deck):return result
            grid.mixed_rng=words(observer().audit(engine._source._env)['all_rng'][6])
            engine._boss_cards=grid
            return engine._show_boss_cards(grid)
    def settle(grid):
        if not hasattr(grid,'mixed_rng'):return give(grid)
        try:
            expected_state,expected_rng,dispatch=preview(grid)
        except Exception:
            # The picker appends the third card before invoking this callback.
            grid.selected=grid.selected[:-1]
            raise
        env=engine._source._env
        frame=dispatch(env,True)
        old.require(tuple(env.observe())==expected_state and words(observer().audit(env)['all_rng'][6])==expected_rng
            and frame.supported_actions[171],'Astrolabe live transition differs from the validated branch')
        return frame
    def preview(grid):
        source=engine._source;env=source._env;names=source._backend.CARD_IDS
        old.require(words(observer().audit(env)['all_rng'][6])==grid.mixed_rng,'Stale transformation RNG')
        source_names=[names[grid.deck[pos][0]-1] for pos in grid.selected]
        faces,end=expected(source_names,grid.mixed_rng)
        def dispatch(twin,refresh):
            raw=grid.raw;frame=None
            for j,pos in enumerate(grid.selected):
                live=old.witness().describe(twin)
                old.require(live['active'] and (live['steps'],live['task'],live['required'],live['selected'])==(raw.engine_steps if refresh else grid.raw.engine_steps+j,2,3,j),'Stale physical grid')
                found=[i for i,(cid,up,k) in enumerate(live['rows']) if k==pos and (cid+1,int(up))==grid.deck[pos][:2]]
                old.require(len(found)==1 and twin.is_valid(81+found[0]) and twin.step(81+found[0]),'Lost selected permanent card')
                if refresh:raw,frame=engine._refresh(raw,81+found[0])
            return frame
        twin=env.clone();dispatch(twin,False)
        before=grid.frame.state.vector;after=tuple(twin.observe())
        removed=set(grid.selected)
        wanted=[(names[c[0]-1],c[1]) for i,c in enumerate(grid.deck) if i not in removed]+faces
        actual=[(names[int(after[k])-1],int(after[k+1])) for k in range(706,706+2*int(after[22]),2)]
        new_max=before[1]-3*source_names.count('Parasite')
        old.require(after[:2]==(min(before[0],new_max),new_max) and before[2:6]==after[2:6]
            and before[12:26]==after[12:26] and before[32:322]==after[32:322] and after[6:10]==(3,0,8,0)
            and actual==wanted and words(observer().audit(twin)['all_rng'][6])==end,'Unexpected mixed Astrolabe result')
        return after,end,dispatch
    engine.step=step;engine._give_boss_cards=settle;engine._mixed_astro_installed=True
    return engine
