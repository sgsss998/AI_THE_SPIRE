"""Single-card sanctuary choices with a carried Darkstone Periapt or Meat on the Bone."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.wing_removal_640.session import current_deck
from ...grids import session as grid
from ...grids.colorless import COLORLESS
from ...opening_edges.shrine import session as wing
from ...event_results import session as events

DARK=events.relic_id('DARKSTONE_PERIAPT')
MEAT=events.relic_id('MEAT_ON_THE_BONE')
transform_origin=_local_dependencies(grid.origin,ACQUIRE=grid.ACQUIRE-{DARK})
prayer_origin=_local_dependencies(wing.source,UNREVIEWED_RELICS=wing.UNREVIEWED_RELICS-{MEAT})


class CarriedGridMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            label=None
            if f and f.page=='DELEGATED' and self._source._current is self._raw and action_id==110:
                v=f.state.vector
                if DARK in v[32:112:2] and transform_origin(f,self._raw,action_id)==(1,'TRANSMORGRIFIER'):label='TRANSMORGRIFIER'
                elif MEAT in v[32:112:2] and prayer_origin(f,self._raw,action_id)=='WING_STATUE':label='WING_STATUE'
            cards=current_deck(self) if label else ()
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if label is None or after.page!='GRID_UNVERIFIED':return after
            w=after.state.vector
            task=1 if label=='TRANSMORGRIFIER' else 4
            expected_hp=v[0]-(7 if task==4 else 0)
            if (w[:6]!=(expected_hp,*v[1:6]) or w[16:26]!=v[16:26] or w[32:322]!=v[32:322]
                or current_deck(self)!=cards or after.engine_steps!=f.engine_steps+1):return after
            pos=grid.positions(self,after,self._raw,cards,task)
            if not pos:return after
            # A curse transformed under Darkstone creates a separate max HP reward.
            # Keep that branch with the existing unverified owner until it has its own retail receipt.
            names=self._source._backend.CARD_IDS
            if task==1 and any(names[cards[i][0]-1] not in grid.GREEN|COLORLESS for i in pos):return after
            picker=self._r7_picker=grid.Picker(task,label,f,after,self._raw,cards,pos,tuple(range(len(pos))))
            return self._shrine_offer(picker,'SHRINE_ACCEPT') if task==4 else self._r7_grid_list(picker)
