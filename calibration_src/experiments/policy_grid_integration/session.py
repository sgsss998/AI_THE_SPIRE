"""Single permanent-deck upgrade/removal, as a model-facing click then confirm decision."""
from dataclasses import dataclass,replace
from numbers import Integral
from threading import RLock
from uuid import uuid4

from experiments.hand_binding_v3.model_env import PolicySession
from experiments.policy_composed import ComposedPolicySession
from experiments.policy_event_integration.session import _EventSource
from experiments.public_grid_confirmation.grid import Grid
from silent_env.canonical_choices import ActionBinding
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

VERSION='silent-composed-grid-confirm-v1'
SPEC=schema()
TASK={3:'upgrade',4:'remove',8:'remove'}
E=SPEC['enums']['Event']
R=SPEC['enums']['RelicId']
ALLOWED_RELICS={R['RING_OF_THE_SNAKE'],R['KUNAI']}
BASIC_NAMES={'Strike_G','Defend_G'}
BIND=2683

def expect(ok, why):
    if not ok: raise InterfaceMismatch(why)

def monotone_bind(deck,shown):
    """The earliest and latest whole-list embeddings must agree at each occurrence."""
    def match(deck,shown):
        pos=0
        out=[]
        for element in shown:
            while pos<len(deck) and deck[pos]!=element:
                pos+=1
            if pos==len(deck):
                return ()
            out.append(pos)
            pos+=1
        return tuple(out)
    first=match(deck,shown)
    reverse=match(tuple(reversed(deck)),tuple(reversed(shown)))
    last=tuple(len(deck)-1-i for i in reversed(reverse))
    if not first or first!=last:
        return None
    return first

def origin(source):
    g=source.storage_state.blocks['global'][0]
    if g['screen']==1:
        if g['event']==E['NEOW']:return 'neow'
        if g['event']==E['LIVING_WALL']:return 'living_wall'
        if g['event']==E['BONFIRE_SPIRITS']:return 'bonfire'
    if g['screen']==7 and g['room']==1:return 'rest'
    if g['screen']==5:return 'map'
    return None

@dataclass(frozen=True)
class Page:
    grid: Grid
    allowed: tuple[int,...]
    source_kind: str

def from_source(source,backend,previous):
    g=source.storage_state.blocks['global'][0]
    task=g['selection_task']
    if g['in_battle'] or g['screen']!=4 or g['ascension']!=20 or task not in TASK:
        return None
    if not ((previous=='neow' and task in (3,4)) or (previous=='rest' and task==3)
           or (previous=='living_wall' and task==4) or (previous in ('map','bonfire') and task==8)):
        return None
    if {row['id'] for row in source.storage_state.blocks['relics'] if row['id'] is not None}-ALLOWED_RELICS:
        return None
    if source.choice_metadata['packet_sha256']!=source.packet_sha256:
        raise InterfaceMismatch('GRID metadata belongs to another capture')
    selection=source.choice_metadata['selection']
    if not (selection['out_of_combat_select_active'] and selection['grid_task_enum']==task and
            selection['grid_pick_count']==g['selection_required']==1 and selection['grid_selected_count']==g['selection_count']==0):
        return None
    deck=tuple((backend.CARD_IDS[r['id']],int(r['upgraded'])) for r in source.storage_state.blocks['deck']
               if r['id'] is not None)
    choices=source.choice_metadata['choices']
    if not 0<len(choices)<=60:
        return None
    shown=[]
    for i,row in enumerate(choices):
        if not (row['slot']==i and row['sim_action']==81+i and row['kind_name']=='CARD'
                and row['source_ref']['container']=='gc.info.toSelectCards.public_grid' and row['source_ref']['public_slot']==i
                and row['legal'] and source.backend_mask[81+i] and row['parameters'][1] in (0,1)):
            return None
        shown.append((row['card_identity']['native_id'],int(row['parameters'][1])))
    slots=monotone_bind(deck,shown)
    if slots is None or {i for i,x in enumerate(source.backend_mask) if x} - set(range(81,81+len(choices))):
        return None
    grid=Grid(tuple((c[0],c[1],i) for c,i in zip(shown,slots)),TASK[task])
    # The only native Bonfire offering observed was a BASIC card with no extra reward.
    allowed=tuple(i for i,c in enumerate(shown) if task!=8 or c[0] in BASIC_NAMES)
    return Page(grid,allowed,'bonfire_basic' if task==8 else previous)

class _GridSource(_EventSource):
    def __init__(self):
        super().__init__()
        self.previous_origin=None
        self.grid_page=None

    def _capture(self):
        f=super()._capture()
        self.grid_page=from_source(f,self._backend,self.previous_origin)
        if self.grid_page is not None:
            compatible=tuple(ActionBinding(110+i,81+i,'grid_commit_backing_card',i) for i in self.grid_page.allowed)
            expect(not f.bindings,'GRID other action binding cannot be silently replaced')
            # These exposed IDs are internal to the outer two-stage UI adapter.
            # Do not present this raw logical choice as a complete native mask.
            self._current=replace(f,bindings=compatible,gaps=('native_grid_optional_inputs_not_fully_verified',))
        return self._current

    def step(self,policy_id,*,frame_id):
        with self._lock:
            old=self._current
            self.previous_origin=origin(old) if old is not None else None
            try:
                return super().step(policy_id,frame_id=frame_id)
            finally:
                self.previous_origin=None

class _GridPolicyCore(PolicySession):
    def __init__(self):
        self._session=_GridSource()
        self._current=None
        self._lock=RLock()

class GridPolicySession:
    """Delegates actual commits through the full composed session; clicks advance only the UI."""
    def __init__(self):
        self._core=_GridPolicyCore()
        self.delegate=ComposedPolicySession(delegate=self._core)
        self._lock=RLock()
        self._current=self._parent=self._page=None
        self._result_action=None

    def _render(self):
        parent=self._parent
        page=self._page
        if page is None:
            self._current=replace(parent,state=replace(parent.state,state_version=VERSION))
            return self._current
        grid=page.grid
        v=list(parent.state.vector)
        expect(v[6]==4 and v[7]==0 and v[27]==1 and v[28]==0,'Grid overlay no longer on same underlying frame')
        pending=grid.pending
        v[28]=int(pending is not None)
        v[BIND:BIND+65]=[2]+[203+x[2] for x in grid.options]+[0]*(64-len(grid.options))
        for i in range(len(grid.options)):
            off=322+i*6
            expect(v[off]==1 and v[off+3]==0 and v[off+5]==1,'Unexpected GRID choice argument encoding')
            v[off+3]=int(pending==i)
            if pending is not None:
                v[off+5]=0
        legal={110+i for i in page.allowed} if pending is None else {172}
        self._current=replace(parent,frame_id=str(uuid4()),page='GRID' if pending is None else 'GRID_CONFIRM',
            state=replace(parent.state,state_version=VERSION,vector=tuple(v)),policy_mask=None,
            supported_actions=tuple(i in legal for i in range(189)),
            action_gaps=('native_grid_cancel_potions_and_other_optional_controls_unverified',))
        return self._current

    def _sync(self,parent):
        self._parent=parent
        self._result_action=None
        self._page=self._core._session.grid_page if parent.page=='DELEGATED' else None
        current=self._render()
        if self._page is None and current.state.vector[6]==4:
            self._current=replace(current,page='GRID_UNVERIFIED',policy_mask=None,supported_actions=(False,)*189,
                action_gaps=('permanent_grid_task_origin_or_occurrence_binding_unverified',))
        return self._current

    def _after_confirm(self,parent,before,selected):
        """Native returns to the originating Leave / Proceed page before the next map."""
        g=self._page
        old=list(before.state.vector)
        after=parent.state.vector
        name=g.source_kind
        cell=706+2*selected[2]
        rows=[tuple(old[i:i+2]) for i in range(706,898,2) if old[i]]
        if g.grid.task=='remove':
            rows.pop(selected[2])
        else:
            rows[selected[2]]=(old[cell],1)
        expected=[x for r in rows for x in r]
        verified=(parent.page=='DELEGATED' and after[6]==5 and after[0:3]==tuple(old[0:3]) and
                  after[22]==len(rows) and after[706:898]==tuple(expected+[0]*(192-len(expected))))
        self._parent=parent
        self._page=None
        rest=name=='rest'
        real_action=171 if rest else 110
        self._result_action=real_action if verified else -1
        # Build from the earlier public grid, retaining no new map choices.
        old[0:3]=after[0:3]
        old[22]=after[22]
        old[706:898]=after[706:898]
        old[6]=7 if rest else 1
        old[9]=0 if rest else E[{'neow':'NEOW','living_wall':'LIVING_WALL','bonfire_basic':'BONFIRE_SPIRITS'}[name]]+1
        old[26:29]=[0,0,0]
        old[322:706]=[0]*384
        old[2968:3114]=[int(rest)]+[0]*145
        old[BIND:BIND+65]=[2]+[0]*64
        # Permanent deck count/misc reflect the actual effect, not the old card.
        old[1763]=after[1763]
        old[2586:2683]=after[2586:2683]
        old[1769]=0 if rest or not verified else 1
        if not rest and verified:
            old[322:328]=[8,0,0,0,0,1]
        self._current=replace(parent,frame_id=str(uuid4()),page='GRID_RESULT' if verified else 'GRID_RESULT_UNVERIFIED',
            state=replace(parent.state,state_version=VERSION,vector=tuple(old)),policy_mask=None,
            supported_actions=tuple(i==self._result_action for i in range(189)),
            action_gaps=('native_grid_result_optional_controls_unverified',))
        return self._current

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            return self._sync(self.delegate.reset(seed,ascension=ascension,final_act=final_act))

    def reset_fixture(self,request):
        with self._lock:
            return self._sync(self.delegate.reset_fixture(request))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            current=self._current
            if current is None or type(frame_id) is not str or current.frame_id!=frame_id:
                raise StaleFrameError('Current GRID/delegate frame required')
            if type(action_version) is not str or action_version!=POLICY_VERSION:
                raise InterfaceMismatch('Wrong A189 action coordinates')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<189:
                raise UnverifiedSemanticsError('Expected an integer A189 decision')
            aid=int(action_id)
            if self._result_action is not None:
                if aid!=self._result_action:
                    raise UnverifiedSemanticsError('Only the observed result-page exit is supported')
                if self.delegate._current is not self._parent or self._core._session._env.steps!=current.engine_steps:
                    raise StaleFrameError('Grid result underlying map moved')
                return self._sync(self._parent)
            if current.page=='GRID_UNVERIFIED':
                raise UnverifiedSemanticsError('Unsupported GRID task or unbound visible row')
            if self._page is None:
                return self._sync(self.delegate.step(aid,frame_id=self._parent.frame_id,action_version=action_version))
            if (self.delegate._current is not self._parent or self._core._current is None
                    or self._core._current.frame_id!=self.delegate._source_id
                    or self._core._session._current.frame_id!=self._core._current.frame_id
                    or self._core._session._env.steps!=self._parent.engine_steps):
                raise StaleFrameError('Underlying grid advanced')
            if not current.supported_actions[aid]:
                raise UnverifiedSemanticsError('No reviewed GRID action for this page/slot')
            grid,sim=self._page.grid.input(aid)
            self._current=None
            if sim is None:
                self._page=replace(self._page,grid=grid)
                return self._render()
            selected=self._page.grid.options[self._page.grid.pending]
            parent=self.delegate.step(110+sim-81,frame_id=self._parent.frame_id,action_version=action_version)
            return self._after_confirm(parent,current,selected)
