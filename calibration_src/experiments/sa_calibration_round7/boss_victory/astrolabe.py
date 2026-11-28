"""Identify three permanent card instances when a boss chest grants Astrolabe."""
from dataclasses import dataclass
from numbers import Integral

from experiments.action193_grid.session import witness
from experiments.permanent_grid193.session import bound
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import NEVER_REMOVE, current_deck
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION, choice_action, choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from ..grids.session import ACQUIRE, GREEN
from ..opening_edges.astrolabe import ASTROLABE
from .chest import PICKER

PAGE = "BOSS_ASTROLABE_GRID"


@dataclass
class Grid:
    frame: object
    raw: object
    deck: tuple
    positions: tuple
    selected: tuple = ()


def opened(engine, before, after, action):
    if before is None or before.page != PICKER or not 110<=action<=112 or after.page != "GRID_UNVERIFIED":
        return None
    i = 322+6*(action-110)
    v, w = before.state.vector,after.state.vector
    raw = engine._raw
    if (v[i:i+2] != (2,ASTROLABE) or w[6:10] != (4,0,8,0) or w[26:29] != (2,3,0)
            or w[3:6] != v[3:6] or w[:3] != v[:3] or w[706:898] != v[706:898]
            or ACQUIRE.intersection(w[32:112:2]) or not bound(raw) or raw is not engine._source._current):
        return None
    deck = current_deck(engine)
    names = engine._source._backend.CARD_IDS
    if any(names[c[0]-1] not in GREEN|NEVER_REMOVE for c in deck):
        return None
    positions = tuple(j for j,c in enumerate(deck) if not c[3] and names[c[0]-1] not in NEVER_REMOVE)
    live = witness().describe(engine._source._env)
    rows = raw.choice_metadata["choices"]
    if (not 3 < len(positions)<=64 or len(rows)!=len(positions) or not live["active"]
            or (live["steps"],live["task"],live["selected"],live["required"])!=(after.engine_steps,2,0,3)
            or list(live["rows"]) != [(deck[j][0]-1,bool(deck[j][1]),j) for j in positions]):
        return None
    for n,(row,j) in enumerate(zip(rows,positions,strict=True)):
        if (not raw.backend_mask[81+n] or (row["slot"],row["sim_action"],row["kind_name"],row["legal"])!=(n,81+n,"CARD",True)
                or row["source_ref"]["container"]!="gc.info.toSelectCards.public_grid" or row["source_ref"]["public_slot"]!=n
                or w[322+6*n:328+6*n]!=(1,*deck[j][:2],0,0,1)):
            return None
    return Grid(after,raw,deck,positions)


class BossAstrolabeMixin:
    def _show_boss_cards(self,g):
        v = list(g.frame.state.vector)
        v[28] = len(g.selected)
        v[2683:2748] = [2,*[203+j for j in g.positions],*[0]*(64-len(g.positions))]
        for i,j in enumerate(g.positions):
            v[325+6*i] = int(j in g.selected)
        choices = [choice_action(i) for i in range(len(g.positions))]
        return self._remove_publish(g.frame,v,PAGE,choices,complete=not any(v[17:22]))

    def _give_boss_cards(self,g):
        env = self._source._env
        raw = g.raw
        for n,pos in enumerate(g.selected):
            live = witness().describe(env)
            require(live["active"] and (live["task"],live["required"],live["selected"],live["steps"]) ==
                    (2,3,n,g.raw.engine_steps+n),"The physical Astrolabe selection changed")
            slots = [j for j,(cid,up,ix) in enumerate(live["rows"]) if ix==pos and (cid+1,int(up))==g.deck[pos][:2]]
            require(len(slots)==1 and env.is_valid(81+slots[0]),"Selected card instance is absent from Astrolabe")
            eid = 81+slots[0]
            require(env.step(eid),"Astrolabe did not consume the selection")
            raw,frame = self._refresh(raw,eid)
            if n<2:
                require(current_deck(self)==g.deck,"Astrolabe transformed a card before three choices were made")
        before,after = g.frame.state.vector,frame.state.vector
        cards = current_deck(self)
        require(after[6:10]==(3,0,8,0) and before[:6]==after[:6] and before[16:26]==after[16:26]
                and before[32:322]==after[32:322] and len(cards)==len(g.deck)
                and cards[:-3]==tuple(c for j,c in enumerate(g.deck) if j not in g.selected)
                and all(c[1:]==(1,0,False) and self._source._backend.CARD_IDS[c[0]-1] in GREEN for c in cards[-3:])
                and frame.supported_actions[171],"The three transformations did not return to the claimed chest")
        return frame

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            before = self._current
            if before is None or before.page != PAGE:
                frame = super().step(action_id,frame_id=frame_id,action_version=action_version)
                grid = opened(self,before,frame,action_id)
                if grid is None:
                    return frame
                self._boss_cards = grid
                return self._show_boss_cards(grid)
            g = self._boss_cards
            if before.frame_id!=frame_id or self._raw is not g.raw or self._source._current is not g.raw or self._source._env.steps!=g.raw.engine_steps:
                raise StaleFrameError("The boss Astrolabe grid changed")
            if action_version!=POLICY_VERSION:
                raise InterfaceMismatch("Expected the current A193 interface")
            if (isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<ACTION_COUNT
                    or not before.supported_actions[action_id]):
                raise UnverifiedSemanticsError("Select a displayed Astrolabe card")
            require(current_deck(self)==g.deck,"The permanent deck changed before Astrolabe settled")
            j = g.positions[choice_slot(action_id)]
            g.selected = tuple(i for i in g.selected if i!=j) if j in g.selected else (*g.selected,j)
            return self._give_boss_cards(g) if len(g.selected)==3 else self._show_boss_cards(g)
