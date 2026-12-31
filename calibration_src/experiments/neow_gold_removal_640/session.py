"""Bind the all-gold Neow price to the existing two-card permanent removal operation."""
from experiments.grid_sources193.session import Removal, RING, held, original_deck, targets
from experiments.public_hand_fees.session import SUFFIX
from experiments.policy_neow_cards.session import require
from dataclasses import replace
from silent_env.silent_a20 import PublicEventsEngine, make_session as ordinary


def all_gold_offer(frame,action,backend):
    if frame is None or frame.page != "NEOW_OFFERS" or action != 112 or frame.engine_steps != 0:
        return False
    v = frame.state.vector
    return (not frame.done and v[:10] == (59,66,99,0,1,20,1,0,10,6)
            and v[16:24] == (2,0,0,0,0,0,13,1) and held(v) == ((RING,0),)
            and v[1769] == 4 and v[334:340] == (9,13,4,0,0,1)
            and frame.supported_actions[action] and original_deck(v,backend))


class GoldRemovalMixin:
    def _remove_publish(self,parent,v,phase,ids,*,complete=False):
        r=getattr(self,"_removal",None)
        if (phase=="REMOVE_LEAVE" and r is not None and r.kind=="neow"
                and all_gold_offer(r.origin,112,self._source._backend)):
            require(tuple(ids)==(110,) and v[16:22]==[2,0,0,0,0,0] and v[22]==11
                    and v[:3]==[59,66,0] and v[1769]==1 and v[2968:2970]==[2,1],
                    "Wrong all-gold Neow Leave receipt")
            complete=True
        return super()._remove_publish(parent,v,phase,ids,complete=complete)

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            prior = self._current
            quoted = all_gold_offer(prior,action_id,self._source._backend)
            frame = super().step(action_id,frame_id=frame_id,action_version=action_version)
            if not quoted or frame.page != "GRID_UNVERIFIED":
                return frame
            raw = self._raw
            v, original = frame.state.vector, prior.state.vector
            require(raw is self._source._current and raw.engine_steps == frame.engine_steps == 1
                    and raw.packet_sha256 == raw.choice_metadata["packet_sha256"] and len(raw.packet_sha256)==64
                    and not frame.done and not any(frame.supported_actions) and self._removal is None
                    and v[:10] == (59,66,0,0,1,20,4,0,10,0) and v[26:29] == (4,2,0)
                    and v[10:26] == original[10:26] and v[32:322] == original[32:322]
                    and v[706:898] == original[706:898] and v[1769] == 12,
                    "The quoted loss of 99 gold did not enter the expected unpaid-card picker")
            positions = targets(raw,frame,self._source._backend,self._source._env)
            require(positions == tuple(range(1,13)),"Opening deck entities disagree with the actual picker")
            self._removal = Removal("neow",prior,frame,raw,positions)
            return self._remove_grid()


class GoldRemovalEngine(GoldRemovalMixin,PublicEventsEngine):
    def _sync(self,frame,proof):
        current = super()._sync(frame,proof)
        version = current.state.state_version.removesuffix(SUFFIX)+"+neow-all-gold-two-removals-v1"+SUFFIX
        self._current = replace(current,state=replace(current.state,state_version=version))
        return self._current


def make_session(engine=None):
    return ordinary(GoldRemovalEngine() if engine is None else engine)
