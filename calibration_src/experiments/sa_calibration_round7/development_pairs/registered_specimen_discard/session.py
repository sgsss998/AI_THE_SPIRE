"""Preserve a certified, inactive Slime Boss while a non-lethal Dagger Throw opens a physical discard menu."""
from dataclasses import replace
from ...death_family import session as family
from ...combat_rewards import split_boss
from ...bonfire_colorless.mixed_hand.selection import REPLACEMENT
from ...ordinary_pairs.horn import cards
from ...event_results.session import relics
from ...shop_range.audit import REL
from ..registered_boss_threshold.session import physical
from ..retail_combat.retained_split import decision_pages
from ..fixed_hand_bottles.session import reader as pile_reader

ids=family.schema()['enums']['CardId']
DAGGER=ids['DAGGER_THROW']+1
NEUTRAL=frozenset(ids[n]+1 for n in ('STRIKE_GREEN','DEFEND_GREEN','SNEAKY_STRIKE'))
UNKNOWN=('death_boundary_unknown',)

def opened(before,after,action,target,initial,current):
    hand,discard,draw=initial[:3]
    n=action%10
    if n>=len(hand) or not draw:return False
    spent=hand[n]
    if spent[0]!=DAGGER or spent[4]!=1 or spent[5] or len(hand)<2 or len(hand)>9:return False
    resulting=hand[:n]+hand[n+1:]+(draw[-1],)
    if (any(c[0] not in NEUTRAL for c in resulting) or len({c[1] for c in resulting})!=len(resulting)
            or current!=(resulting,discard,draw[:-1],*initial[3:])):return False
    a,b=before.state.vector,after.state.vector
    pre,post=split_boss.ROWS(a),split_boss.ROWS(b)
    amount=12 if spent[2] else 9
    return (a[:26]==b[:26] and a[32:322]==b[32:322] and a[898:901]==b[898:901] and a[901]-1==b[901]
            and a[902]==b[902] and after.engine_steps==before.engine_steps+1
            and pre[target][3]==0 and pre[target][1]-amount==post[target][1] and post[target][1]>post[target][2]//2
            and all(x==y for i,(x,y) in enumerate(zip(pre,post)) if i!=target)
            and pre[target][:1]+pre[target][2:]==post[target][:1]+post[target][2:])

def attach(owner,engine):
    pages=decision_pages(owner)
    if pages._backing is not engine or pages._source is not None or hasattr(pages,'_specimen_hand'):
        raise family.r3.InterfaceMismatch('Install the physical split/discard observer before reset')
    pages._specimen_hand=True
    old=pages._publish;previous=None;active=None
    def publish(f):
        nonlocal previous,active
        origin=pages._source;past=previous;prior=active;previous=None;active=None
        a=getattr(pages,'_last_action',None);out=old(f);v=f.state.vector
        raw=engine._raw
        if (f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or any(v[17:22]) or raw is None
                or raw is not engine._source._current or raw.engine_steps!=f.engine_steps or not raw.packet_sha256
                or raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or raw.raw_base[993:1253]!=v[993:1253]):return out
        rows=split_boss.ROWS(v)
        if tuple(r[0] for r in rows)!=(split_boss.CHILDREN[0],split_boss.INVALID,split_boss.CHILDREN[1],0,0):return out
        inherited=getattr(pages,'_split_boss_row',None)
        if (not inherited or inherited[0]!=(v[3:6],rows[0][2],rows[2][2]) or out.state.vector[1045:1097]!=inherited[1]
                or inherited[1][0]!=split_boss.PARENT or inherited[1][2]<=0):return out
        names={REL.get(r) for r,n in relics(v)}
        if 'THE_SPECIMEN' not in names or not names<={'THE_SPECIMEN','THE_BOOT','RING_OF_THE_SNAKE'}:return out
        env=engine._source._env;w=family.r3.ordinary.observer().inspect(env)
        if (not physical(rows,w) or not w['in_battle'] or not w['undecided'] or not w['has_specimen'] or
                w['steps']!=f.engine_steps or any(w[k] for k in ('card_queue','over','end_queued','turn_ended','has_horn'))
                or any(m['powers'].get('POISON',0) for m in w['rows'])):return out
        piles=(*cards(engine),tuple(tuple(c) for c in pile_reader().exhaust(env)))
        if w['input']==1 and not w['queue']:
            if prior and prior[0] is origin and a==172:
                _,start,spent,sel,remaining=prior
                if len(sel)!=1 or not 0<=sel[0]<len(start[0]):raise family.r3.InterfaceMismatch('Missing confirmed discard object')
                selected=start[0][sel[0]]
                displayed=tuple(start[0][j] for j in remaining)
                if (piles!=(displayed,start[1]+(selected,spent),*start[2:]) or
                        v[:26]!=origin.state.vector[:26] or v[898:903]!=origin.state.vector[898:903] or
                        v[993:1253]!=origin.state.vector[993:1253]):
                    raise family.r3.InterfaceMismatch('Discarded physical card or spent Dagger Throw differs')
            if (not out.action_gaps and out.policy_mask==out.supported_actions and
                    family.checked_bindings(f,raw,env,{1},False)):
                previous=(f,piles)
            return out
        if not (w['input']==2 and w['queue']==1 and raw.hand_order.active and
                family.checked_bindings(f,raw,env,{1},True) and out.action_gaps==UNKNOWN and not any(out.supported_actions)):return out
        sel=raw.choice_metadata['selection'];picked=tuple(raw.hand_order.selected);layout=raw.hand_order
        if (sel['task_name']!='DISCARD' or sel['pick_count']!=1 or not sel['multi_task'] or not sel['combat_select_active']
                or sel['can_pick_zero'] or sel['can_pick_any_number'] or len(picked)>1 or len(piles[0])!=len(layout.all)
                or set(layout.remaining+picked)!=set(range(len(piles[0]))) or len(set(x[1] for x in piles[0]))!=len(piles[0])):return out
        if prior and prior[0] is origin:
            if piles!=prior[1] or origin.state.vector[993:1253]!=v[993:1253]:return out
            start,spent=prior[1:3]
        else:
            if not (past and past[0] is origin and type(a) is int and (10<=a<20 or 30<=a<40)
                    and origin.supported_actions[a] and opened(origin,f,a,a//10-1,past[1],piles) and not picked):return out
            start,spent=piles,past[1][0][a%10]
        expected=({172,179} if picked else set(range(110,110+len(piles[0]))))
        if {j for j,on in enumerate(f.supported_actions) if on}!=expected:return out
        if not picked and (f.action_gaps or f.policy_mask!=f.supported_actions):return out
        active=(f,start,spent,picked,tuple(layout.remaining))
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=None if picked else f.supported_actions,
                              action_gaps=(REPLACEMENT,) if picked else ())
        return pages._current
    pages._publish=publish
    return owner
