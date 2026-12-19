"""Original single-hand previews and two-pick Sacred Bark liquid memories."""
from dataclasses import dataclass, replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from experiments.hand_binding_v3.hand_binding import Layout
from experiments.policy_setup_confirmation.session import advance
from ....death_family import session as ordinary
from ....death_family.thief_rewards.observation.build import build
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

ENUM=schema()["enums"]
LIQUID=ENUM["Potion"]["LIQUID_MEMORIES"]+1
BARK=ENUM["RelicId"]["SACRED_BARK"]+1
HAND={"NIGHTMARE":ENUM["CardId"]["NIGHTMARE"]+1,"FORETHOUGHT":ENUM["CardId"]["FORETHOUGHT"]+1}
LIQUID_TASK="LIQUID_MEMORIES_POTION"
HAND_PAGE="R7_COMBAT_SINGLE_HAND"
GRID_PAGE="R7_SACRED_BARK_DISCARD_GRID"
PAGES=(HAND_PAGE,GRID_PAGE)


@lru_cache(maxsize=1)
def probe():
    with TemporaryDirectory() as tmp:
        return build(tmp,Path(__file__).with_name("physical.cpp"),"_r7_remaining_choices")


def cards(e):
    return tuple(tuple(tuple(card) for card in pile) if i<4 else tuple(pile)
                 for i,pile in enumerate(probe().cards(e._source._env,e._source._env.steps)))


@dataclass
class Menu:
    task: str
    raw: object
    base: object
    objects: tuple
    layout: Layout|None
    picked: int|None=None


def identify(e,before,aid,f):
    if (not before or before.done or f.done or before.page!=f.page or f.page!="DELEGATED"
            or f.state.vector[3:8]!=before.state.vector[3:8] or f.state.vector[5:8]!=(20,9,1)
            or f.engine_steps!=before.engine_steps+1):
        return None
    raw=e._raw;core=e._source._env
    if raw is None or raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.engine_steps!=core.steps:return None
    meta=raw.choice_metadata;sel=meta["selection"];task=sel["task_name"]
    if task not in (*HAND,LIQUID_TASK):return None
    if (meta["packet_sha256"]!=raw.packet_sha256 or sel["input_state"]!=2 or not sel["combat_select_active"]
            or sel["multi_task"] or sel["can_pick_zero"] or sel["can_pick_any_number"] or raw.hand_order.active
            or raw.bindings or any(f.supported_actions)):
        return None
    a=before.state.vector;v=f.state.vector
    if task==LIQUID_TASK:
        if (aid not in (70,71) or a[17+aid-70]!=LIQUID or v[17+aid-70] or BARK not in v[32:112:2]
                or sel["pick_count"]!=2 or v[903]>8):return None
        container="bc.cards.discardPile"
    else:
        if (not 0<=aid<10 or a[1253+6*aid]!=HAND[task] or sel["pick_count"] not in (0,1)
                or task=="FORETHOUGHT" and a[1254+6*aid]):return None
        container="bc.cards.hand"
    objects=cards(e);rows=meta["choices"];sequence=objects[1] if task==LIQUID_TASK else objects[0]
    size=len(sequence)
    if not (3 if task==LIQUID_TASK else 2)<=size<=(60 if task==LIQUID_TASK else 10) or size!=len(rows):return None
    if {j for j,enabled in enumerate(raw.backend_mask) if enabled}!=set(range(81,81+size)):return None
    if len({card[1] for card in sequence})!=size:return None
    for j,(c,r) in enumerate(zip(sequence,rows)):
        ref=r["source_ref"];offset=322+6*j
        if (not r["legal"] or not r["described"] or r["kind_name"]!="CARD" or r["slot"]!=j or r["sim_action"]!=81+j
                or ref["container"]!=container or ref["public_slot"]!=j or ref["base_offset"]!=offset
                or r["card_identity"]["observation_id"]!=c[0] or tuple(r["parameters"][:2])!=(c[0],c[2])
                or v[offset:offset+6]!=(1,c[0],c[2],0,0,1) or not core.is_valid(81+j)):
            return None
    return Menu(task,raw,f,objects,None if task==LIQUID_TASK else Layout(tuple(range(size)),()))


class CombatChoiceMixin:
    def _remaining_choice_frame(self,menu):
        v=list(menu.base.state.vector)
        if menu.layout is None:
            n=len(menu.objects[1])
            buttons=set(range(110,110+n)); page=GRID_PAGE
            if menu.picked is not None:
                v[28]=1;v[325+6*menu.picked]=1
        else:
            layout=menu.layout;size=len(menu.objects[0]);page=HAND_PAGE
            v[2683:2684+size]=[2,*layout.ranks()]
            v[27:29]=[1,len(layout.selected)]
            for j in range(size):
                v[325+6*j]=v[1258+6*j]=int(j in layout.selected)
            buttons=set(range(110,110+len(layout.remaining)))
            if layout.selected:buttons.update((172,179))
        mask=tuple(i in buttons for i in range(len(menu.base.supported_actions)))
        gaps=("combat_selection_inventory_unverified",) if any(v[17:22]) else ()
        self._current=replace(menu.base,frame_id=str(uuid4()),page=page,state=replace(menu.base.state,vector=tuple(v)),
                              supported_actions=mask,policy_mask=None if gaps else mask,action_gaps=gaps)
        return self._current

    def _remaining_commit_hand(self,m):
        chosen,=m.layout.selected
        order=m.layout.remaining+(chosen,)
        old=m.objects; card=old[0][chosen]
        task=m.raw.choice_metadata["selection"]["task_enum"]
        self._current=None;self._remaining_menu=None
        probe().hand(self._source._env,m.raw.engine_steps,task,order)
        raw,g=self._refresh(m.raw,81+chosen)
        hand,pile,draw,pending,amounts=cards(self)
        kept=tuple(old[0][j] for j in order[:-1])
        if m.task=="NIGHTMARE":
            if hand!=kept+(card,) or pending[-1][:3]!=card[:3] or amounts[-1]!=3:
                raise InterfaceMismatch("Nightmare did not retain and register the actual selected card")
        else:
            if hand!=kept or not draw or draw[0][:5]!=card[:5] or bool(draw[0][5])!=bool(card[5] or card[3]>0):
                raise InterfaceMismatch("Forethought did not send the chosen occurrence to the bottom")
        return g

    def _remaining_commit_grid(self,m,second):
        src=self._source;env=src._env
        wanted=[m.objects[1][i] for i in (m.picked,second)]
        before=m.raw;self._current=None;self._remaining_menu=None
        for j,c in enumerate(wanted):
            hand,discard,*_=cards(self)
            matches=[i for i,value in enumerate(discard) if value==c]
            if len(matches)!=1 or before.choice_metadata["selection"]["task_name"]!=LIQUID_TASK or before.choice_metadata["selection"]["pick_count"]!=2-j:
                raise InterfaceMismatch("The current discard pile no longer contains the selected physical card")
            eid=81+matches[0]
            if not env.is_valid(eid) or not env.step(eid) or env.steps!=before.engine_steps+1:
                raise InterfaceMismatch("Liquid Memories did not advance the intended selection")
            before,g=self._refresh(before,eid)
        hand,discard,*_=cards(self)
        actual=hand[len(m.objects[0]):]
        if ([c[1] for c in actual]!=[c[1] for c in wanted] or hand[:len(m.objects[0])]!=m.objects[0]
                or discard!=tuple(c for c in m.objects[1] if c[1] not in {z[1] for z in wanted})
                or any(c[4]!=(old[4] if old[4]<0 else 0) for c,old in zip(actual,wanted))):
            raise InterfaceMismatch("The two selected occurrences, their order or their cost changed")
        return g

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            if f and f.page in PAGES:
                m=self._remaining_menu
                if (m is None or f.frame_id!=frame_id or self._raw is not m.raw or self._source._current is not m.raw
                        or self._source._env.steps!=m.raw.engine_steps):raise StaleFrameError("The combat card selection changed")
                if action_version!=f.action_version:raise InterfaceMismatch("Expected the published action version")
                if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<len(f.supported_actions) or not f.supported_actions[action_id]:
                    raise UnverifiedSemanticsError("No such card selection is available")
                if cards(self)!=m.objects:raise StaleFrameError("Card occurrences changed before selection")
                if m.layout is None:
                    slot=action_id-110
                    if m.picked is not None and m.picked!=slot:return self._remaining_commit_grid(m,slot)
                    m.picked=None if m.picked==slot else slot
                elif action_id==172:return self._remaining_commit_hand(m)
                else:m.layout=advance(m.layout,action_id)
                return self._remaining_choice_frame(m)
            post=super().step(action_id,frame_id=frame_id,action_version=action_version)
            m=identify(self,f,action_id,post)
            if m is None:return post
            self._remaining_menu=m
            return self._remaining_choice_frame(m)


def attach(owner):
    node=owner
    while not isinstance(node,ordinary.r3.TransitionSession):
        node=next((v for k,v in vars(node).items() if k in ("base","delegate","owner","_owner")),None)
        if node is None:raise InterfaceMismatch("No combat owner for the live picker")
    pages=node.pages
    if pages._source is not None or getattr(pages,"_remaining_choice_attached",False):raise InterfaceMismatch("Attach once before reset")
    publish=pages._publish
    def guarded(f):
        last=pages._source
        r=publish(f)
        if last is None or f.done or last.state.vector[3:6]!=f.state.vector[3:6] or not f.state.vector[7]:return r
        if pages.phase!=ordinary.r3.phase.UNKNOWN or not(f.page in PAGES or last.page in PAGES):return r
        e=pages._backing;raw=e._source._current
        if e._raw is not raw or raw.raw_base[993:1253]!=f.state.vector[993:1253] or raw.engine_steps!=f.engine_steps:return r
        w=ordinary.r3.ordinary.observer().inspect(e._source._env)
        checked=ordinary.casualties(f,w)
        if not checked:return r
        if f.page in PAGES:
            menu=e._remaining_menu
            if menu is None or raw is not menu.raw or w["input"]!=2:return r
        elif not (f.page=="DELEGATED" and w["input"]==1 and not w["queue"] and ordinary.checked_bindings(f,raw,e._source._env,set(checked[0]+checked[1]),False)):
            return r
        pages.phase=ordinary.r3.phase.CLEAR
        pages._current=replace(r,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=f.action_gaps)
        return pages._current
    pages._publish=guarded
    pages._remaining_choice_attached=True
    return owner
