"""Bind the physical draw-pile selection exit and ordinary Slime Boss splits while holding Horn."""
from dataclasses import replace
from ...draw_attack import session as attack
from ...combat_rewards import split_boss as boss
from ...ordinary_pairs import horn,horn_shuffle
from ...combat_edges.last_stops.poison_split import session as poison
from ...death_family import session as battle
from ..retail_combat.retained_split import decision_pages

CARDS=battle.schema()['enums']['CardId']
BANE=CARDS['ASCENDERS_BANE']+1
RELICS=battle.schema()['enums']['RelicId']
P=next(b for b in battle.schema()['base_blocks'] if b['name']=='player')
ENERGIZED=P['offset']+next(i for i,f in enumerate(P['fields']) if f['name']=='status_energized')

def split_draw(engine):
    piles=horn.cards(engine)
    exhausted,shuffle,_=horn_shuffle.reader().read(engine._source._env)
    return piles,tuple(tuple(z) for z in exhausted),tuple(shuffle)

def normal_draw(old,new):
    (hand,discard,draw,*tail),exhausted,initial=old
    (fresh,used,rest,*new_tail),new_exhausted,final=new
    if tail!=new_tail:return False
    ethereal=tuple(c for c in reversed(hand) if c[0]==BANE)
    if new_exhausted!=exhausted+tuple((c[0],c[1],c[4]) for c in ethereal):return False
    spent=discard+tuple(c for c in reversed(hand) if c[0]!=BANE)
    if len(draw)>=5:return fresh==tuple(reversed(draw[-5:])) and used==spent and rest==draw[:-5] and initial==final
    n=5-len(draw)
    if len(spent)<n:return False
    shuffled,words=horn_shuffle.deck(spent,initial)
    return fresh==tuple(reversed(draw))+tuple(reversed(shuffled[-n:])) and not used and rest==shuffled[:-n] and words==final

def lineage(before,frame,action):
    a,b=before.state.vector,frame.state.vector
    first=boss.ROWS(a)[0]
    if (action!=170 or first[0]!=boss.PARENT or first[7]!=boss.SPLIT_INTENT or
            a[3:10]!=b[3:10] or a[0:3]!=b[0:3] or a[902]+1!=b[902] or
            b[901]!=3+(RELICS['ECTOPLASM']+1 in b[32:112:2])+a[ENERGIZED]):return None
    if not first[poison.POISON]:return boss.split_receipt(before,frame,None,action)
    return poison.receipt(before,frame,action)

def attach(owner):
    pages=decision_pages(owner)
    if pages._source is not None or getattr(pages,'_verified_weapon_and_horn',False):raise ValueError('Install before reset')
    previous=pages._publish
    saved_grid=None;saved_boss=None;mark=None
    def show(f):
        nonlocal saved_grid,saved_boss,mark
        before=pages._source;action=getattr(pages,'_last_action',None);old_grid,saved_grid=saved_grid,None
        old_boss,saved_boss=saved_boss,None
        out=previous(f);e=pages._backing;raw=e._raw;v=f.state.vector
        if (f.done or v[5:8]!=(20,9,1) or raw is not e._source._current or raw.engine_steps!=f.engine_steps or
                raw.raw_base[993:1253]!=v[993:1253]):mark=None;return out
        env=e._source._env
        if f.page==attack.GRID:
            original=attack.menu(e,replace(f,page='DELEGATED'))
            if original and original==getattr(e,'_r7_skill_grid',None):
                saved_grid=(f,original[1],original[2],tuple(int(x) for x in v[993:1253]))
            return out
        if f.page!='DELEGATED' or f.policy_mask!=f.supported_actions or f.action_gaps:return out
        first=boss.ROWS(v)[0]
        horn_present=horn.HORN in v[32:112:2]
        if first[0]==boss.PARENT and horn_present:
            mark=None
            if first[7]==boss.SPLIT_INTENT:saved_boss=(f,split_draw(e))
            return out
        support=None;stubs=set()
        if old_grid and old_grid[0] is before and before.engine_steps+1==f.engine_steps and before.state.vector[3:10]==v[3:10]:
            _,cards,positions,actors=old_grid
            lookup={attack.choice_action(i):j for i,j in enumerate(positions)}
            if action not in lookup or actors!=v[993:1253]:return out
            taken=lookup[action]
            hand,discard,draw,*other=cards
            if (horn.cards(e)!=(hand+(draw[taken],),discard,draw[:taken]+draw[taken+1:],*other) or
                    before.state.vector[:3]!=v[:3] or before.state.vector[898:903]!=v[898:903]):return out
            w=battle.r3.ordinary.observer().inspect(env)
            casualties=battle.casualties(f,w)
            if not casualties or not casualties[0] or casualties[1]:return out
            stubs=set(casualties[0]);support=w
        elif horn_present and v[4:9]==(1,20,9,1,7) and first[0]==boss.CHILDREN[0]:
            if old_boss and old_boss[0] is before:
                mark=lineage(before,f,action)
                if mark and not normal_draw(old_boss[1],split_draw(e)):mark=None
            else:
                mark=boss.split_receipt(before,f,mark,action) if mark and before is not None else None
            if not mark:return out
            w=battle.r3.ordinary.observer().inspect(env);bodies=w['rows'];rows=boss.ROWS(v)
            if (w['physical_order']!=[0,-1,2] or w['alive']!=2 or len(bodies)!=3 or
                    [m['id'] for m in bodies]!=['SPIKE_SLIME_L','INVALID = 0','ACID_SLIME_L'] or
                    any((m['hp'],m['max'],m['block'],m['targetable'])!=(*r[1:4],bool(r[6])) for m,r in zip(bodies,rows)) or
                    any(m[k] for m in bodies for k in ('escaping','will_escape','half_dead'))):return out
            stubs={1};support=w
        if (support is None or support['steps']!=f.engine_steps or not support['in_battle'] or not support['undecided'] or
                any(support[k] for k in ('over','end_queued','card_queue','turn_ended','has_specimen')) or
                support['input']!=1 or support['queue'] or not battle.checked_bindings(f,raw,env,stubs,False)):return out
        if out.action_gaps!=('death_boundary_unknown',) and not (mark and not out.action_gaps):return out
        state=out.state
        if mark:
            v=list(state.vector);v[1045:1097]=mark[1]
            state=replace(state,vector=tuple(v));pages._split_boss_row=mark
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(out,state=state,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=show;pages._verified_weapon_and_horn=True
    return owner
