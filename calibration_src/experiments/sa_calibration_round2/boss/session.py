"""R2 receipt-backed immediate chest claims and settled louse hand actions, on the R1 engine."""
from dataclasses import replace
from experiments.compact_transitions193 import TransitionSession
from experiments.common_relic193.rules import relic_id
from experiments.ordinary_targeting193 import session as ordinary
from experiments.poison_death193.session import SettledSession
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round1.actions.chest_candidate import CandidateSession, FlexChest, FlexSetup
from experiments.sa_calibration_round2.frontiers import FrontiersEngine
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.treasure_reward_640.session import KEY, RELIC, ChestRewards, bound_rows, opening, initial_inventory
from silent_env.silent_a20 import _base_session

CHEST_RELICS={relic_id("HORN_CLEAT"),relic_id("THE_COURIER")}
LOUSE_IDS={ordinary.MONSTERS[v]+1 for v in ("GREEN_LOUSE","RED_LOUSE")}
def card_ids(*names):
    return {ordinary.CARDS[name]+1 for name in names}
DEFENSE=card_ids("DEFEND_GREEN","DEFLECT","CLOAK_AND_DAGGER")
ATTACK=card_ids("STRIKE_GREEN","NEUTRALIZE","SHIV","FLYING_KNEE")
RING=relic_id("RING_OF_THE_SNAKE")
CLEAT=relic_id("HORN_CLEAT")


def reviewed_inventory(v):
    return initial_inventory(v) or (v[23]==2 and v[32:36]==(RING,0,CLEAT,0) and not any(v[36:112]))


opened=_local_dependencies(opening,initial_inventory=reviewed_inventory)


class Chest(FlexChest):
    __init__=_local_dependencies(ChestRewards.__init__,initial_inventory=reviewed_inventory)

    def _publish(self):
        super()._publish()
        for i,(kind,arg) in enumerate(self.rows):
            if kind!=RELIC or arg not in CHEST_RELICS or (KEY,2) not in self.rows:
                continue
            # bound_rows verifies live engine choice slot, action, kind and source ref;
            # ChestRewards.step validates the entire inventory and coupled key removal.
            aid=110+i
            view=self.view.policy
            if aid not in view.unknown_actions:
                continue
            self._actions[aid]=("relic",81+i)
            self.view=replace(self.view,policy=replace(view,
                mask189=tuple(flag or j==aid for j,flag in enumerate(view.mask189)),
                unknown_actions=tuple(j for j in view.unknown_actions if j!=aid)))


class ChestSetup(FrontiersEngine.setup_class):
    def _capture(self,source):
        if self._ordinary_run and self._reward is None and opened(self._prior,source):
            try:
                packet=self._provider.peek()
                if any(kind==RELIC and arg in CHEST_RELICS for kind,arg in bound_rows(self._provider,packet)):
                    self._reward=Chest(self._provider)
            except Unsupported:
                pass
        return super()._capture(source)


class BossEngine(FrontiersEngine):
    setup_class=ChestSetup


class BossPages(SettledSession):
    def _ordinary_frame(self,frame,previous,prior_mark):
        result=super()._ordinary_frame(frame,previous,prior_mark)
        v=frame.state.vector
        occupied=[r for r in ordinary.rows(v) if r[0]]
        if (len(occupied)!=3 or any(r[0] not in LOUSE_IDS for r in occupied)
                or v[23]!=1 or v[32:34]!=(RING,0)):
            return result
        if result is None:
            # An additional ordinary louse can die before another input. Require the
            # preceding verified louse episode, fixed original slots and a settled queue.
            raw=self._backing._source._current
            base=self._backing._current
            if (not prior_mark or frame is not self._parent._current or raw is not self._backing._raw or
                    base.state.vector!=v or frame.page!="DELEGATED" or frame.action_gaps or frame.done or
                    not v[7] or v[4:6]!=(1,20) or not(frame.engine_steps==base.engine_steps==raw.engine_steps)):
                return None
            witness=ordinary.observer().inspect(self._backing._source._env)
            if (witness["steps"]!=frame.engine_steps or not witness["in_battle"] or not witness["undecided"] or witness["input"]!=1
                    or any(witness[k] for k in ("over","turn_ended","end_queued","queue","card_queue","has_horn","has_specimen"))
                    or witness["physical_order"]!=[0,1,2] or witness["alive"]!=1):
                return None
            dead=tuple(j for j,m in enumerate(witness["rows"]) if m["hp"]==0)
            oldrows=ordinary.rows(previous.state.vector)
            if len(dead)!=2 or tuple(raw.raw_base[993:1253])!=v[993:1253]:
                return None
            for j,(m,r) in enumerate(zip(witness["rows"],occupied,strict=True)):
                if ((ordinary.MONSTERS[m["id"]]+1,m["hp"],m["max"],m["block"])!=r[:4] or
                    (r[0],r[2])!=(oldrows[j][0],oldrows[j][2]) or m["escaping"] or m["half_dead"] or m["will_escape"]):
                    return None
                if j in dead and (m["targetable"] or r[4:10]!=(1,0,0,0,0,0) or set(m["powers"])-{"STRENGTH","WEAK"}):
                    return None
                if j not in dead and (not m["targetable"] or r[4:7]!=(0,0,1)):return None
            newdead=[j for j in dead if oldrows[j][1]>0]
            mark=(v[3],v[4],tuple((m["id"],m["max"]) for m in witness["rows"]),dead)
            if newdead:
                a=self._last_action
                if len(newdead)!=1 or not isinstance(a,int) or a//10!=newdead[0]+1 or not previous.supported_actions[a]:return None
            elif prior_mark!=mark:return None
            values=list(v)
            for j in dead:
                for field in (21,23):values[993+52*j+field]=0
            result=tuple(values),tuple(bool(i==170 and frame.supported_actions[i]) for i in range(193)),mark
        values,bits,tag=result
        new=list(bits)
        for i in range(10):
            c=values[1253+6*i:1259+6*i]
            if c[0] in DEFENSE and c[3:5]==(1,0) and frame.supported_actions[i]:
                new[i]=True
            if c[0] in ATTACK and c[3:5]==(1,1):
                for j,r in enumerate(occupied):
                    aid=(j+1)*10+i
                    if r[1]>0 and r[6]==1 and frame.supported_actions[aid]:new[aid]=True
        return values,tuple(new),tag

class BossSession(CandidateSession):
    pass

def make_engine():
    return BossEngine()

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    if not isinstance(engine,BossEngine):
        raise TypeError("Expected a BossEngine-owned session")
    facade=_base_session(engine)
    node=facade
    while not isinstance(node,TransitionSession):
        node=node.delegate
    assert type(node.pages) is SettledSession and node._frame is None
    node.pages=BossPages(delegate=node.pages._parent,backing=node.backing)
    return BossSession(facade)
