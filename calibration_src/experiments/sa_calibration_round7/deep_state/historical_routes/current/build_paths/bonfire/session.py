"""Bind a third-act Bonfire's original permanent-card entities and tier-specific payment."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round7.opening_edges.shrine import session as shrine
from experiments.sa_calibration_round7.bonfire_colorless import session as retail
from experiments.sa_calibration_round7.grids import session as grids
from silent_env.observation import schema

POISON = schema()['enums']['Potion']['POISON_POTION']+1
TIERS = retail.RARITY
commit = _local_dependencies(shrine.ShrineRemovalMixin._r7_grid_commit,TIERS=TIERS)

def install(engine):
    if engine._current is not None or getattr(engine,'_third_act_bonfire',False):
        raise RuntimeError('Install once before reset')
    previous=engine.step
    normal_commit=engine._r7_grid_commit
    selected=None

    def finish(group):
        if group is selected:
            return commit(engine,group)
        return normal_commit(group)

    def step(action,*,frame_id,action_version):
        nonlocal selected
        with engine._lock:
            before=engine._current
            raw=engine._raw
            started=False
            if before is not None and raw is not None:
                v=before.state.vector
                started=(not before.done and before.page=='DELEGATED' and before.frame_id==frame_id
                    and v[4:8]==(3,20,5,0) and 110<=action<117 and v[3]>0
                    and raw is engine._source._current and raw.engine_steps==before.engine_steps
                    and not ({shrine.DOLL}|shrine.HEALING).intersection(v[32:112:2])
                    and {x for x in v[17:22] if x}<={POISON}
                    and any(b.policy_id==action and b.operation=='choose_map_node' for b in raw.bindings))
            cards=shrine.current_deck(engine) if started else None
            after=previous(action,frame_id=frame_id,action_version=action_version)
            if not started or after.page!='GRID_UNVERIFIED':
                return after
            w=after.state.vector
            if (after.engine_steps!=before.engine_steps+1 or w[3]!=v[3]+1 or w[4:10]!=(3,20,4,0,3,0)
                    or w[:3]!=v[:3] or w[12:24]!=v[12:24] or w[26:29]!=(8,1,0) or w[32:112]!=v[32:112]
                    or cards!=shrine.current_deck(engine)):
                return after
            slots=grids.positions(engine,after,engine._raw,cards,8)
            if not slots:
                return after
            names=engine._source._backend.CARD_IDS
            if any(TIERS.get(names[cards[pos][0]-1]) not in retail.SAFE_TIERS and
                   not (names[cards[pos][0]-1]=='Injury' and shrine.CIRCLET not in v[32:112:2]) for pos in slots):
                return after
            selected=grids.Picker(8,'BONFIRE_SPIRITS',after,after,engine._raw,cards,slots,tuple(range(len(slots))))
            engine._r7_picker=selected
            return engine._shrine_offer(selected,'SHRINE_INTRO')
    engine._r7_grid_commit=finish
    engine.step=step
    engine._third_act_bonfire=True
    return engine
