"""Bind the chest's Bottled Flame to the original permanent attack instance and position."""
from dataclasses import replace
from types import MethodType
from experiments.action193_grid.session import witness
from experiments.wing_removal_640.session import observer,current_deck
from silent_env.canonical_choices import ActionBinding
from ..shop_extra.session import BOTTLES,CARD_TYPES
from ..event_results import session as events

FLAME=events.relic_id('BOTTLED_FLAME')


def install(engine):
    source=engine._source
    previous=source._capture
    def capture(self):
        f=previous();v=f.raw_base
        self._chest_bottle=()
        if (f.done or v[5:10]!=(20,4,0,6,0) or v[26:29]!=(7,1,0) or set(v[32:112:2])&BOTTLES!={FLAME}
                or any(81<=b.simulator_id<=144 for b in f.bindings)):return f
        deck=observer().deck(self._env)
        slots=[j for j,c in enumerate(deck) if CARD_TYPES[str(c[0]-1)]=='ATTACK' and not c[3]]
        w=witness().describe(self._env);rows=f.choice_metadata['choices']
        if (not w['active'] or w['steps']!=f.engine_steps or w['task']!=7 or w['selected']!=0 or w['required']!=1 or
                not 1<=len(slots)<=60 or len(slots)!=len(rows) or len(rows)!=len(w['rows']) or f.packet_sha256!=f.choice_metadata['packet_sha256']):return f
        bindings=[]
        for i,(r,(ci,up,j)) in enumerate(zip(rows,w['rows'],strict=True)):
            if (j not in slots or deck[j][:2]!=(ci+1,up) or not r['legal'] or not r['described'] or not f.backend_mask[81+i]
                    or r['sim_action']!=81+i or r['slot']!=i or r['kind_name']!='CARD' or r['parameters'][:2]!=(ci+1,int(up))
                    or r['source_ref']['container']!='gc.info.toSelectCards.public_grid'):return f
            bindings.append((j,i))
        if sorted(j for j,i in bindings)!=slots:return f
        self._chest_bottle=tuple(sorted(bindings,reverse=True))
        self._current=replace(f,bindings=f.bindings+tuple(ActionBinding(110+i,81+i,'chest_bottle_attack',i) for j,i in bindings))
        return self._current
    source._capture=MethodType(capture,source)
    shell=engine._inner
    original_sync=shell._sync
    def sync(self,parent):
        frame=original_sync(parent)
        if (parent.page=='CHEST_BOTTLE_ATTACK' and frame.page=='GRID_UNVERIFIED' and source._chest_bottle
                and parent is self.delegate._current and self._page is None and parent.engine_steps==frame.engine_steps):
            self._current=replace(frame,page=parent.page,supported_actions=parent.supported_actions,policy_mask=parent.policy_mask,
                                  action_gaps=parent.action_gaps)
            return self._current
        return frame
    shell._sync=MethodType(sync,shell)
    return engine


def project(f,engine):
    v=f.state.vector
    if set(v[32:112:2])&BOTTLES!={FLAME}:return f
    deck=current_deck(engine)
    if len(deck)!=v[22] or any(row[:2]!=v[706+2*i:708+2*i] for i,row in enumerate(deck)):return f
    cells=list(v);changed=False
    loc=[j for j,c in enumerate(deck) if c[3]]
    if len(loc)==1 and CARD_TYPES[str(deck[loc[0]][0]-1)]=='ATTACK':
        cells[3114:3118]=(2,loc[0]+1,0,0);changed=True
    if f.page=='CHEST_BOTTLE_ATTACK':
        slots=engine._source._chest_bottle
        if slots:
            cells[2683:2748]=[2,*[203+j for j,i in slots],*[0]*(64-len(slots))];changed=True
    return replace(f,state=replace(f.state,vector=tuple(cells))) if changed else f
