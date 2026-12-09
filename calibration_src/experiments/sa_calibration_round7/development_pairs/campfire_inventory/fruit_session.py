"""Preserve the consumed Fruit Juice and its health gain when reopening a Coffee Dripper campfire."""
from dataclasses import replace
from experiments.policy_neow_cards.session import require
from ...grids.session import POTION,positions
from .session import DISCARD_ONLY,GAPS

FRUIT=POTION['FRUIT_JUICE']+1

def install(engine):
    listing=engine._r7_grid_list
    drink=engine._use_grid_potion
    back=engine._return_shifted
    def shifted(p):
        return p is not None and p is getattr(engine,'_shifted_grid',None) and p is engine._r7_picker and p.task==3 and p.label=='REST' and p.mapped is None
    def show(p):
        f=listing(p)
        if (not shifted(p) or f.page!='PERMANENT_CARD_GRID' or p.selected is not None or not set(f.action_gaps)&GAPS
                or p.raw is not engine._source._current or f is not engine._current or p.raw.engine_steps!=f.engine_steps):
            return f
        belt=f.state.vector[17:22]
        if FRUIT not in belt or set(belt)-{0,FRUIT}-DISCARD_ONLY:return f
        raw=p.raw
        if raw is not engine._raw or raw.raw_base[17:22]!=belt or positions(engine,p.base,raw,p.cards,3)!=p.positions:return f
        cached,uses=getattr(engine,'_grid_drinks',(None,{}))
        expected={173,*range(110,110+len(p.positions))}
        drinks={}
        for i,b in enumerate(belt):
            if not b:continue
            if not raw.backend_mask[75+i] or not any(q.policy_id==105+i and q.simulator_id==75+i for q in raw.bindings):return f
            expected.add(105+i)
            if b==FRUIT:
                expected.add(70+i);drinks[70+i]=50+5*i
        if (cached is not raw or drinks!=uses or expected!={i for i,b in enumerate(f.supported_actions) if b}
                or p.selectable!=tuple(range(len(p.positions)))):return f
        engine._current=replace(f,policy_mask=f.supported_actions,action_gaps=())
        return engine._current
    def consume(p,raw,aid,eid):
        if not shifted(p) or raw.raw_base[17+aid-70]!=FRUIT:return drink(p,raw,aid,eid)
        shadow=engine._shifted_fire
        require(shadow.steps+1==raw.engine_steps and shadow.is_valid(eid),'Original campfire cannot drink this potion')
        trial=shadow.clone()
        require(trial.step(eid),'Campfire potion did not apply')
        f=drink(p,raw,aid,eid)
        expected=tuple(trial.observe())
        require(trial.steps+1==engine._source._env.steps and expected[:3]==f.state.vector[:3]
                and expected[16:26]==f.state.vector[16:26] and expected[32:322]==f.state.vector[32:322],
                'The campfire failed to preserve the potion or its health effect')
        engine._shifted_fire=trial
        p.consumed_fruit=True
        return f
    def restore(p,current):
        if not shifted(p) or not getattr(p,'consumed_fruit',False):return back(p,current)
        engine._inventory_shadow=engine._shifted_fire
        restored=engine._return_inventory_fire(p)
        engine._shifted_grid=engine._shifted_fire=None
        return restored
    engine._r7_grid_list=show
    engine._use_grid_potion=consume
    engine._return_shifted=restore
    return engine
