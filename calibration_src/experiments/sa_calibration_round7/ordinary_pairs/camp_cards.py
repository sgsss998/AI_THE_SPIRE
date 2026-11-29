"""At the Bonfire Spirits, retain a carried bottle and allow sacrificing a proven colorless card."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..opening_edges.shrine import session as shrine
from ..bonfire_colorless import session as colored

commit_colored=bind(shrine.ShrineRemovalMixin._r7_grid_commit,TIERS=colored.RARITY)

def install(engine):
    show=engine._r7_grid_list
    commit=engine._r7_grid_commit
    def selectable(p):
        if (p.label!='BONFIRE_SPIRITS' or p.task!=8 or p is not engine._r7_picker or p.mapped is not None or
                p.raw is not engine._raw or p.raw is not engine._source._current or
                p.raw.engine_steps!=engine._source._env.steps):
            return ()
        v=p.raw.raw_base
        if set(v[32:112:2])&(shrine.HEALING|{shrine.DOLL}) or shrine.current_deck(engine)!=p.cards:
            return ()
        if shrine.positions(engine,p.base,p.raw,p.cards,p.task)!=p.positions:
            return ()
        ids=engine._source._backend.CARD_IDS
        return tuple(j for j,i in enumerate(p.positions) if ids[p.cards[i][0]-1] in colored.COLORLESS
                     and colored.RARITY[ids[p.cards[i][0]-1]] in colored.SAFE_TIERS)
    def grid(p):
        extra=selectable(p)
        if extra:
            p.selectable=tuple(sorted(set(p.selectable).union(extra)))
        return show(p)
    def settle(p):
        if p.selected is not None and p.selected in selectable(p):
            return commit_colored(engine,p)
        return commit(p)
    engine._r7_grid_list=grid
    engine._r7_grid_commit=settle
    return engine
