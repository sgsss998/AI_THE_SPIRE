"""Keep the surviving large slime after its sibling dies before either has split."""
from dataclasses import replace
from ..bronze_setup.session import family,InterfaceMismatch
from ...combat_rewards import split_boss as boss
from ...hand_edges.session import controls

def attach(owner):
    node=owner
    while not isinstance(node,family.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner') if k in vars(node)),None)
        if node is None:raise InterfaceMismatch('Missing battle decision owner')
    pages=node.pages;old=pages._publish
    if node._frame is not None or getattr(pages,'_large_slime_victim',False):raise InterfaceMismatch('Install before reset')
    previous_corpse=None
    def publish(f):
        nonlocal previous_corpse
        before=pages._source;boss_row=getattr(pages,'_split_boss_row',None);aid=getattr(pages,'_last_action',None)
        r=old(f);v=f.state.vector
        if not boss_row or f.done or v[4:9]!=(1,20,9,1,7) or before is None or before.state.vector[3:9]!=v[3:9]:
            previous_corpse=None;return r
        rows=boss.ROWS(v);names=(boss.CHILDREN[0],boss.INVALID,boss.CHILDREN[1],0,0)
        if tuple(one[0] for one in rows)!=names or boss_row[0]!=(v[3:6],rows[0][2],rows[2][2]):return r
        corpses=[i for i in (0,2) if rows[i][1]==0];live=[i for i in (0,2) if rows[i][6]]
        if len(corpses)!=1 or len(live)!=1:return r
        victim=corpses[0];start=993+52*victim;hp=before.state.vector[start+1]
        if previous_corpse!=victim and not (hp>0 and (isinstance(aid,int) and 0<=aid<60 or
                aid==170 and hp<=before.state.vector[start+family.STATUS['POISON']])):return r
        e=pages._backing;raw=e._raw;w=family.r3.ordinary.observer().inspect(e._source._env);m=w['rows']
        if (raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]
                or w['steps']!=f.engine_steps or w['physical_order']!=[0,-1,2] or tuple(x['id'] for x in m)!=('SPIKE_SLIME_L','INVALID = 0','ACID_SLIME_L')
                or w['alive']!=1 or not w['in_battle'] or not w['undecided'] or w['over'] or w['queue'] and w['input']==1
                or any(w[k] for k in ('card_queue','end_queued','turn_ended','has_horn','has_specimen'))
                or any((z['hp'],z['max'],z['block'],z['targetable'])!=(*row[1:4],bool(row[6])) or z['escaping'] or z['will_escape'] or z['half_dead']
                       for z,row in zip(m,rows)) or set(m[victim]['powers'])-family.RESIDUAL):return r
        previous_corpse=victim;pages._split_boss_row=boss_row
        values=list(r.state.vector);values[1045:1097]=boss_row[1]
        if not hp:values[start+10:start+52]=[0]*42
        if f.page=='SETUP_HAND':
            if w['input']!=2 or not controls(e,f,raw):return r
            gaps=('setup_potion_controls_unverified',) if any(v[17:22]) else ()
        elif f.page=='DELEGATED' and f.supported_actions==f.policy_mask and not f.action_gaps:
            hand=w['input']==2 and raw.hand_order.active
            if not (hand or w['input']==1) or not family.checked_bindings(f,raw,e._source._env,{1,victim},hand):return r
            gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        else:return r
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(r,state=replace(r.state,vector=tuple(values)),supported_actions=f.supported_actions,
                               policy_mask=None if gaps else f.supported_actions,action_gaps=gaps)
        return pages._current
    pages._publish=publish;pages._large_slime_victim=True
    return owner
