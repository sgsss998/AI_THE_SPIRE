"""Keep a settled louse death and Nightmare's independent hand selections on their own clocks."""
from dataclasses import replace
from ..following_combat.session import decision_pages
from ..registered_round23_corpse_clock import timers as t
from ...combat_edges.last_stops.choices import session as single
battle=t.battle
CE=battle.STATUS['CORPSE_EXPLOSION'];CURL=battle.STATUS['CURL_UP']
RING=battle.schema()['enums']['RelicId']['RING_OF_THE_SNAKE']+1
PAIR=(t.wire('RED_LOUSE'),t.wire('GREEN_LOUSE'))

def physical(e,f):
    raw=e._raw;v=f.state.vector
    if (f.done or v[5:8]!=(20,9,1) or e._source._current is not raw or f.engine_steps!=raw.engine_steps or
        raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or any(v[17:22]) or v[23]!=1 or v[32]!=RING):return
    rows=t.actors(v)
    if t.species(rows)!=PAIR:return
    w=t.world(e)
    if (w['steps']!=f.engine_steps or w['physical_order']!=[0,1] or w['has_horn'] or w['has_specimen'] or
        not w['in_battle'] or not w['undecided'] or any(w[k] for k in ('turn_ended','end_queued','card_queue','over')) or
        any(m[k] for m in w['rows'] for k in ('half_dead','escaping','will_escape')) or
        any((m['hp'],m['max'],m['block'],m['targetable'])!=(r[1],r[2],r[3],bool(r[6])) for m,r in zip(w['rows'],rows))):return
    return w,rows

def predicted(f,rows):
    a,b=rows
    return (f.page=='DELEGATED' and f.policy_mask==f.supported_actions and not f.action_gaps and f.supported_actions[170]
            and a[6] and b[6] and a[1]>0 and b[3]==0 and t.status(a)=={CE:1,t.POISON:a[t.POISON]}
            and a[t.POISON]>=a[1] and b[1]>a[2] and t.status(b)=={CURL:b[CURL]} and b[CURL]>0)

def hand(f,e,raw):
    m=getattr(e,'_remaining_menu',None)
    if not m or m.task!='NIGHTMARE' or m.raw is not raw or not m.layout or m.objects!=single.cards(e):return False
    v=f.state.vector;selected,remaining=m.layout.selected,m.layout.remaining
    if len(selected)>1 or set(remaining+selected)!=set(range(len(m.objects[0]))) or v[2683:2684+len(remaining)+len(selected)]!=(2,*m.layout.ranks()):return False
    expected={110+i for i in range(len(remaining))}
    if selected:expected|={172,179}
    return expected=={a for a,x in enumerate(f.supported_actions) if x} and not f.action_gaps and f.policy_mask==f.supported_actions

def install_engine(engine):return engine
def install(owner):
    pages=decision_pages(owner);previous=pages._publish;e=pages._backing
    pending=None;settled=None
    def publish(f):
        nonlocal pending,settled
        before=pages._source;last,pending=pending,None;out=previous(f);values=physical(e,f)
        if not values:settled=None;return out
        w,rows=values;a,b=rows;env=e._source._env;action=getattr(pages,'_last_action',None);raw=e._raw
        if (last and before is last[0] and action==170 and w['turn']==last[1]+1 and not a[6] and b[6]
            and a[1]==a[3]==0 and b[1]==last[2][1][1]-last[2][0][2] and a[2]==last[2][0][2]
            and b[2]==last[2][1][2] and f.page=='DELEGATED' and w['input']==1 and not w['queue']
            and a[CE]==1 and a[t.POISON]==last[2][0][t.POISON]-1):
            settled=env,tuple(f.state.vector[3:6]),(a[2],b[2])
        if w['input']==1 and not w['queue'] and predicted(f,rows):pending=(f,w['turn'],rows)
        if settled!=(env,tuple(f.state.vector[3:6]),(a[2],b[2])) or a[6] or not b[6]:settled=None;return out
        # Original death cleanup has already run during the preceding enemy turn.
        new=list(out.state.vector);new[1003:1045]=[0]*42
        if out.action_gaps==('death_boundary_unknown',):
            ok=(f.page==single.HAND_PAGE and w['input']==2 and hand(f,e,raw))
            if f.page=='DELEGATED' and before is not None and before.page==single.HAND_PAGE and action==172:
                ok=w['input']==1 and not w['queue'] and battle.checked_bindings(f,raw,env,{0},False) and not f.action_gaps and f.policy_mask==f.supported_actions
            if ok:
                pages.phase=battle.r3.phase.CLEAR
                out=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        out=pages._current=replace(out,state=replace(out.state,vector=tuple(new)))
        return out
    pages._publish=publish
    return owner
