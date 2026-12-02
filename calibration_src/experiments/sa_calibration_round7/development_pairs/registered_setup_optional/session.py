"""Keep a previously settled party unchanged while selecting a physical card for Setup or Liquid Memories."""
from dataclasses import replace
from collections import Counter
from ..mushroom_discard_picker import session as memories
from . import unload
from ..retail_combat.retained_split import decision_pages
from ...death_family import session as battle
from ...hand_edges.session import controls
from ...ordinary_pairs.horn import cards
from ...selection_inventory.session import REPLACEMENT

SETUP=battle.schema()['enums']['CardId']['SETUP']+1
PARTIES={
    ('FUNGI_BEAST','ACID_SLIME_M'):0,
    ('FUNGI_BEAST','SPIKE_SLIME_M'):0,
    ('FUNGI_BEAST','RED_LOUSE'):0,
    ('SENTRY','SENTRY','SENTRY'):2,
}
def board(e,f,input_state,queue,allowed):
    v=f.state.vector;raw=e._raw
    if (f.done or v[5:8]!=(20,9,1) or raw is None or raw is not e._source._current or
            raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']
            or raw.raw_base[993:1253]!=v[993:1253]):return None
    rows=battle.r3.ordinary.rows(v)
    if not any(tuple(r[0] for r in rows if r[0])==tuple(battle.MONSTERS[n]+1 for n in party)
               and rows[idx][1]==0 and not rows[idx][6] for party,idx in allowed.items()):return None
    w=battle.r3.ordinary.observer().inspect(e._source._env)
    actors=w['rows'];ids=tuple(m['id'] for m in actors);j=allowed.get(ids)
    if (j is None or w['steps']!=f.engine_steps or w['input']!=input_state or w['queue']!=queue
            or not w['in_battle'] or not w['undecided'] or w['alive']!=len(ids)-1 or w['physical_order']!=list(range(len(ids)))
            or any(w[k] for k in ('over','card_queue','turn_ended','end_queued','has_horn','has_specimen'))):return None
    for i,(m,r) in enumerate(zip(actors,rows)):
        if (r[:4]!=(battle.MONSTERS[m['id']]+1,m['hp'],m['max'],m['block']) or any(m[k] for k in ('half_dead','escaping','will_escape'))
                or bool(r[6])!=m['targetable'] or m['targetable']!=(i!=j) or bool(m['hp'])!=m['targetable']):return None
    if any(any(r) for r in rows[len(ids):]):return None
    return j

def liquid_board(e,f,mode):
    return board(e,f,mode,0,{('GREEN_LOUSE','GREEN_LOUSE'):1})

def attach_liquid(owner,e):
    pages=decision_pages(owner);old=pages._publish;last=None;opened=None
    def publish(f):
        nonlocal last,opened
        before=pages._source;prior=opened;opened=None;visible=last
        action=getattr(pages,'_last_action',None)
        out=old(f);last=(f,out)
        if before is None or visible is None or visible[0] is not before or f.done or f.engine_steps!=before.engine_steps+1:return out
        v=f.state.vector;prev=before.state.vector
        if v[3:10]!=prev[3:10] or v[993:1253]!=prev[993:1253] or any(v[17:22]):return out
        if f.page==memories.memory.PAGE and type(action) is int and 70<=action<75:
            if (out.action_gaps!=memories.UNKNOWN or any(out.supported_actions) or liquid_board(e,f,2) is None
                    or visible[1].action_gaps or not visible[1].supported_actions[action]):return out
            truth=memories.memory.eligible(e,before,action,replace(f,page='DELEGATED',supported_actions=tuple(False for _ in f.supported_actions)))
            if not truth or truth!=getattr(e,'_single_memory',None):return out
            raw,hand,pile=truth
            if (v[:16]!=prev[:16] or v[22:26]!=prev[22:26] or v[28:112]!=prev[28:112] or
                    (v[26],v[27])!=(12,1) or f.action_gaps or f.policy_mask!=f.supported_actions or
                    {i for i,x in enumerate(f.supported_actions) if x}!=set(range(110,110+len(pile)))):return out
            published=visible[1].state.vector[993:1253];opened=(f,hand,pile,published)
        elif prior and before is prior[0] and f.page=='DELEGATED':
            _,hand,pile,published=prior
            if not 110<=action<110+len(pile) or liquid_board(e,f,1) is None:return out
            i=action-110;t=pile[i];received=(*t[:4],min(t[4],0),*t[5:])
            if (memories.memory.objects(e._source._env)!=(hand+(received,),pile[:i]+pile[i+1:]) or f.action_gaps or
                out.action_gaps not in ((),memories.UNKNOWN) or not battle.checked_bindings(f,e._raw,e._source._env,{1},False)):return out
        else:return out
        state=list(out.state.vector);state[993:1253]=published
        out=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=f.supported_actions,policy_mask=f.supported_actions,action_gaps=())
        pages.phase=battle.r3.phase.CLEAR;pages._current=out;last=(f,out)
        return out
    pages._publish=publish

def attach(owner,e):
    unload.install(e)
    attach_liquid(owner,e)
    pages=decision_pages(owner);old=pages._publish;previous=None;active=None;tracked=None
    if pages._backing is not e or pages._source is not None or hasattr(pages,'_registered_setup'):
        raise battle.r3.InterfaceMismatch('Attach a single card-choice observer before reset')
    pages._registered_setup=True
    def publish(f):
        nonlocal previous,active,tracked
        origin=pages._source;past=previous;prior=active;previous=active=None
        a=getattr(pages,'_last_action',None);out=old(f);v=f.state.vector
        if f.done or v[5:8]!=(20,9,1) or any(v[17:22]) or f.page not in ('DELEGATED','SETUP_HAND'):
            tracked=None
            return out
        if (f.page=='DELEGATED' and tracked is not None and tracked[0]==v[3:6] and
                board(e,f,2,1,{('FUNGI_BEAST','SPIKE_SLIME_M'):0})==0 and
                e._raw.hand_order.active and (meta:=e._raw.choice_metadata['selection'])['task_name']=='DISCARD'
                and meta['pick_count']==1 and meta['multi_task'] and not meta['can_pick_zero']):
            raw=e._raw;layout=raw.hand_order;piles=cards(e)
            if prior and prior[0] is origin and len(prior)==7 and prior[-1]=='dagger':
                _,start,spent,_,_,published,_=prior
                if piles!=start or origin.state.vector[993:1253]!=v[993:1253]:return out
            else:
                if not past or past[0] is not origin or not isinstance(a,int) or not (20<=a<30 or 0<=a<10):return out
                _,initial,published=past;idx=a%10
                if idx>=len(initial[0]) or layout.selected:return out
                spent=initial[0][idx]
                ids=battle.schema()['enums']['CardId']
                survivors=initial[0][:idx]+initial[0][idx+1:]
                if not origin.supported_actions[a] or spent[5] or spent[4]!=1:return out
                if a>=20:
                    if (spent[0]!=ids['DAGGER_THROW']+1 or not initial[2] or
                            piles!=(survivors+(initial[2][-1],),initial[1],initial[2][:-1],*initial[3:])):return out
                elif spent[0]==ids['SURVIVOR']+1:
                    if (piles!=(survivors,*initial[1:]) or origin.state.vector[993:1253]!=v[993:1253]
                            or v[901]+1!=origin.state.vector[901] or v[900]<origin.state.vector[900]):return out
                else:
                    count=4 if spent[2] else 3
                    if (spent[0]!=ids['ACROBATICS']+1 or len(initial[2])<count or origin.state.vector[993:1253]!=v[993:1253] or
                            len(piles[0])!=len(survivors)+count or piles[0][:len(survivors)]!=survivors or
                            v[901]+1!=origin.state.vector[901] or piles[3:]!=initial[3:] or
                            Counter(piles[0][len(survivors):]+piles[1]+piles[2])!=Counter(initial[1]+initial[2])):return out
                    drawn_from_stack=min(len(initial[2]),count)
                    if piles[0][len(survivors):len(survivors)+drawn_from_stack]!=tuple(reversed(initial[2]))[:drawn_from_stack]:return out
                start=piles
            if not battle.checked_bindings(f,raw,e._source._env,{0},True):return out
            active=(f,start,spent,0,layout,published,'dagger')
            state=list(out.state.vector);state[993:1045]=published[:52]
            gaps=(REPLACEMENT,) if layout.selected else ()
            pages.phase=battle.r3.phase.CLEAR
            pages._current=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=f.supported_actions,
                policy_mask=None if gaps else f.supported_actions,action_gaps=gaps)
            return pages._current
        if prior and len(prior)==7 and prior[-1]=='dagger' and prior[0] is origin:
            if not (a==172 and f.page=='DELEGATED' and len(prior[4].selected)==1 and board(e,f,1,0,PARTIES)==0
                    and not f.action_gaps and f.policy_mask==f.supported_actions
                    and battle.checked_bindings(f,e._raw,e._source._env,{0},False)):return out
            _,start,spent,_,layout,published,_=prior
            selected=start[0][layout.selected[0]]
            expected=(tuple(start[0][k] for k in layout.remaining),start[1]+(selected,spent),*start[2:])
            if cards(e)!=expected:return out
            state=list(out.state.vector);state[993:1045]=published[:52]
            pages.phase=battle.r3.phase.CLEAR
            pages._current=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=f.supported_actions,policy_mask=f.supported_actions,action_gaps=())
            previous=(f,expected,pages._current.state.vector[993:1253])
            return pages._current
        is_menu=f.page=='SETUP_HAND'
        j=board(e,f,2 if is_menu else 1,1 if is_menu else 0,PARTIES)
        if j is None:return out
        if is_menu:
            enabled=controls(e,f,e._raw)
            if not enabled:return out
            layout=e._inner.delegate._layout
            piles=cards(e)
            if prior and prior[0] is origin:
                _,start,spent,_,old_layout,published=prior
                if piles!=start or origin.engine_steps!=f.engine_steps or origin.state.vector[993:1253]!=v[993:1253]:return out
                if not (a==179 and old_layout.selected or isinstance(a,int) and 110<=a<110+len(old_layout.remaining)):return out
            else:
                if not (past and past[0] is origin and type(a) is int and 0<=a<10 and not layout.selected
                        and origin.supported_actions[a] and f.engine_steps==origin.engine_steps+1
                        and origin.state.vector[993:1253]==v[993:1253]):return out
                _,initial,published=past
                if a>=len(initial[0]):return out
                spent=initial[0][a]
                if spent[0]!=SETUP or piles[0]!=initial[0][:a]+initial[0][a+1:] or piles[1:]!=initial[1:]:return out
                start=piles
            if len({c[1] for c in start[0]})!=len(start[0]):return out
            active=(f,start,spent,j,layout,published)
        else:
            if tracked is not None and (tracked[0]!=v[3:6] or tracked[1]!=j or v[993+52*j:996+52*j]!=tracked[2]):
                tracked=None
            if prior and prior[0] is origin and a==172:
                _,(hand,discard,draw,*rest),spent,idx,layout,published=prior
                if idx!=j or len(layout.selected)!=1:return out
                target=hand[layout.selected[0]];placed=list(target);placed[5]=int(bool(target[5] or target[3]>0))
                expected=(tuple(hand[k] for k in layout.remaining),discard+(spent,),draw+(tuple(placed),),*rest)
                if (cards(e)!=expected or f.engine_steps!=origin.engine_steps+1 or v[993:1253]!=origin.state.vector[993:1253]
                        or f.action_gaps or f.policy_mask!=f.supported_actions
                        or not battle.checked_bindings(f,e._raw,e._source._env,{j},False)):return out
            elif (tracked is not None and out.action_gaps==('death_boundary_unknown',) and not any(out.supported_actions)
                    and not f.action_gaps and f.policy_mask==f.supported_actions
                    and battle.checked_bindings(f,e._raw,e._source._env,{j},False)):
                published=list(v[993:1253]);published[52*j:52*j+52]=tracked[3]
            else:
                if not out.action_gaps and out.policy_mask==out.supported_actions and any(out.supported_actions):
                    previous=(f,cards(e),out.state.vector[993:1253])
                return out
        if is_menu:
            if set(out.action_gaps)-{'setup_optional_controls_outside_observed_scope','death_boundary_unknown'}:return out
        elif out.action_gaps not in ((),('death_boundary_unknown',)):return out
        result=list(out.state.vector);result[993:1253]=published
        out=replace(out,state=replace(out.state,vector=tuple(result)),supported_actions=f.supported_actions,policy_mask=f.supported_actions,action_gaps=())
        pages.phase=battle.r3.phase.CLEAR;pages._current=out
        if not is_menu:
            previous=(f,cards(e),out.state.vector[993:1253])
            tracked=(v[3:6],j,v[993+52*j:996+52*j],out.state.vector[993+52*j:1045+52*j])
        return out
    pages._publish=publish
    return owner
