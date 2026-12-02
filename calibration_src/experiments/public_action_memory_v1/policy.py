"""Optional same-frame v3 card memory on the previously compiled A189 model entry point."""
from collections import Counter
from dataclasses import dataclass, replace
import json
from pathlib import Path
from threading import RLock

from experiments.hand_binding_v3.model_env import PolicySession
from experiments.public_card_attributes_v3.attributes import Attributes
from .adapters import sim_action_from_fields
from .memory import Card, Frame, MemoryGap, PublicActionMemory, need

ROOT=Path(__file__).resolve().parents[2]
VERSION='silent-hand-v3-public-memory-3118-audit-v1'
# The leading availability slot is followed by four v3 slots per populated card.
DYNAMIC={'hand':(1774,10),'draw':(1815,64),'discard':(2072,64)}
KNOWN=2775
COUNT_KNOWN=1773

@dataclass(frozen=True)
class MemoryProjection:
    vector: tuple
    state_version: str
    history_status: str
    reason: str | None
    training_eligible: bool=False

def _view(source,backend,run):
    st=source.storage_state
    need(st.base==source.raw_base and source.choice_metadata['packet_sha256']==source.packet_sha256,
         'source rows and selection are from different frames')
    blocks=st.blocks
    if not blocks['global'][0]['in_battle']:
        return None,None
    def cards(pile):
        return tuple(Card(backend.CARD_IDS[c['id']],c['upgraded']) for c in blocks[pile] if c['id'] is not None)
    raw=cards('hand')
    order=source.hand_order
    hand=tuple(raw[i] for i in order.remaining)
    chosen=tuple(raw[i] for i in order.selected)
    public_draw=cards('draw')
    player=blocks['player'][0]
    clean=not any(c['id'] is not None for c in blocks['relics']) and not any(v for k,v in player.items() if k.startswith('status_'))
    return Frame(run,source.frame_id,hand,chosen,tuple(sorted(public_draw)),cards('discard'),cards('exhaust'),
                 tuple(Attributes() for c in hand),player['turn'],clean),public_draw

def _fixture_opening(request,view,source,backend):
    if not request or not view or request.get('op')!='reset_fixture':
        return False
    cfg=request['fixture']
    name=cfg['case_id']
    if name not in ('setup','setup-upgraded','forethought','forethought-upgraded'):
        return False
    template=json.loads((ROOT/'native_fixture_work/templates'/(name+'.json')).read_text())
    template.update(initialization_id=cfg['initialization_id'],ascension=cfg['ascension'])
    if template!=cfg or cfg['ascension'] not in (0,20) or cfg['relics'] or not view.cost_context_reviewed:
        return False
    def key(row):
        return Card(row['id'],bool(row['upgrades']))
    master=tuple(Card(backend.CARD_IDS[r['id']],r['upgraded']) for r in source.storage_state.blocks['deck'] if r['id'] is not None)
    return (source.engine_steps==0 and view.turn==0 and not view.chosen and not view.discard and not view.exhaust
            and view.hand==tuple(map(key,cfg['opening_hand'])) and Counter(master)==Counter(map(key,cfg['deck']))
            and Counter(view.hand+view.draw)==Counter(master))

class PublicMemoryProvider:
    """May be installed by any audit wrapper that carries actual CandidateFrames between steps."""
    def __init__(self,backend):
        self.backend=backend
        self.memory=None
        self.source=None
        self.reason='no_verified_opening'
        self.run=None

    def reset(self,source,*,fixture=None):
        self.source=source
        self.memory=None
        self.run=source.frame_id
        self.reason='no_verified_clean_public_opening'
        view,_=_view(source,self.backend,self.run)
        if _fixture_opening(fixture,view,source,self.backend):
            self.memory=PublicActionMemory(view,clean_opening=True)
            self.reason=None

    def step(self,previous_source,binding146,current_source):
        if self.source is None or self.source.frame_id!=previous_source.frame_id or self.source.packet_sha256!=previous_source.packet_sha256:
            self.memory=None
            self.reason='stale_source_transition'
        self.source=current_source
        if self.memory is not None:
            try:
                need(current_source.engine_steps==previous_source.engine_steps+1,'simulator did not consume exactly one move')
                before,_=_view(previous_source,self.backend,self.run)
                after,_=_view(current_source,self.backend,self.run)
                need(before is not None and after is not None,'memory context crossed a combat boundary')
                op=sim_action_from_fields(before,previous_source.choice_metadata['selection'],
                                          previous_source.backend_mask,binding146)
                self.memory.accept(before,op,after,evidence=f'{previous_source.packet_sha256}:A146:{binding146}:{current_source.packet_sha256}')
            except (MemoryGap,ValueError,KeyError,IndexError) as exc:
                self.memory=None
                self.reason=str(exc)

    def project(self,model_frame,source):
        """Overlay on this exact model's vector. Virtual pages need a separately proved source binding."""
        need(self.source is not None and self.source.frame_id==source.frame_id and self.source.packet_sha256==source.packet_sha256,
             'memory provider source not current')
        need(model_frame.frame_id==source.frame_id and model_frame.packet_sha256==source.packet_sha256,
             'memory overlay requires same candidate frame token and actual packet')
        vector=list(model_frame.state.vector)
        need(len(vector)==3118,'unexpected model width')
        frame,public_draw=_view(source,self.backend,self.run)
        if frame is None:
            return MemoryProjection(tuple(vector),VERSION,'unknown','outside_combat')
        tracked=self.memory is not None
        if tracked:
            facts=self.memory.output(frame)
            draw=self.memory.draw_rows(frame,public_draw)
            slots=[None]*(len(frame.hand)+len(frame.chosen))
            for row,values in zip(source.hand_order.all,facts['hand_slots']+facts['selected_slots']):
                slots[row]=values
            groups=dict(hand=slots,draw=draw['slots'],discard=facts['discard_slots'])
        else:
            groups={key:None for key in DYNAMIC}
        for key,(offset,capacity) in DYNAMIC.items():
            rows=groups[key]
            count=len(frame.hand)+len(frame.chosen) if key=='hand' else len(getattr(frame,key))
            # Available per-card partial groups describe exactly four slots per
            # occurrence, even if all four are unknown. Unknown lineage leaves
            # the group unavailable on nonempty piles.
            if rows is None and count:
                vector[offset:offset+1+4*capacity]=[0]*(1+4*capacity)
                continue
            rows=rows or []
            need(len(rows)==count and len(rows)<=capacity,'incorrect dynamic row count')
            flat=[v for row in rows for v in row]
            vector[offset:offset+1+4*capacity]=[2,*flat,*([0]*(4*capacity-len(flat)))]
        if tracked and all(r['public_draw_index_plus_one'] is not None for r in draw['positions']):
            positions=draw['positions']
            out=[x for r in positions for x in (r['public_draw_index_plus_one'],r['from_top'],r['from_bottom'])]
            vector[COUNT_KNOWN]=len(positions)
            vector[KNOWN:KNOWN+193]=[2,*out,*([0]*(192-len(out)))]
        else:
            vector[COUNT_KNOWN]=0
            vector[KNOWN:KNOWN+193]=[0]*193 if frame.draw else [2,*([0]*192)]
        return MemoryProjection(tuple(vector),VERSION,'tracked' if tracked else 'unknown',self.reason)


class MemoryPolicySession:
    """Normal reset/step client. Underlying HAND policy interface remains versioned independently."""
    def __init__(self):
        self.delegate=PolicySession()
        self.provider=PublicMemoryProvider(self.delegate._session._backend)
        self.current=None
        self._lock=RLock()

    def _result(self,frame):
        source=self.delegate._session._current
        self.current=replace(frame,state=self.provider.project(frame,source))
        return self.current

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            frame=self.delegate.reset(seed,ascension=ascension,final_act=final_act)
            self.provider.reset(self.delegate._session._current)
            return self._result(frame)

    def reset_fixture(self,request):
        with self._lock:
            frame=self.delegate.reset_fixture(request)
            self.provider.reset(self.delegate._session._current,fixture=request)
            return self._result(frame)

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            before=self.delegate._session._current
            # All validation and execution belongs to the delegate. A rejected action changes no history.
            frame=self.delegate.step(action_id,frame_id=frame_id,action_version=action_version)
            binding=next(b for b in before.bindings if b.policy_id==action_id)
            self.provider.step(before,binding.simulator_id,self.delegate._session._current)
            return self._result(frame)
