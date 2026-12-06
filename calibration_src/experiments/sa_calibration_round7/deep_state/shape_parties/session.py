"""Keep the real living shapes after a physically defeated Spiker or Exploder."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ...death_family import session as family
from ...hand_edges.session import controls
from ..city_parties.session import inspector
NAMES=('REPULSOR','EXPLODER','SPIKER')
IDS={family.MONSTERS[n]+1 for n in NAMES}
check=inspector(NAMES,NAMES)

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat decision owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_three_shapes',False):raise InterfaceMismatch('Install before reset')
    previous=pages._publish;settled=set()
    def publish(f):
        last=pages._source;aid=getattr(pages,'_last_action',None);result=previous(f);v=f.state.vector
        rows=family.r3.ordinary.rows(v);spec=tuple(row[0] for row in rows if row[0])
        if (f.done or v[4:9]!=(3,20,9,1,5) or not 3<=len(spec)<=4 or not set(spec)<=IDS):
            settled.clear();return result
        if last is None or last.state.vector[3:8]!=v[3:8] or pages._source is not f:return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        w=family.r3.ordinary.observer().inspect(e._source._env);pair=check(f,w)
        if not pair or pair[1]:return result
        dead=set(pair[0])
        for slot in dead-settled:
            i=993+52*slot
            hp=last.state.vector[i+1];poison=last.state.vector[i+family.STATUS['POISON']]
            expired=(aid==170 and last.engine_steps+1==f.engine_steps and w['turn']==3
                     and last.state.vector[i]==family.MONSTERS['EXPLODER']+1 and hp>poison
                     and last.state.vector[i+6:i+10]==(1,17,0,0))
            if hp>0 and ((isinstance(aid,int) and 0<=aid<60) or aid==170 and hp<=poison or expired):settled.add(slot)
        if dead!=settled:return result
        if f.page=='SETUP_HAND':
            if w['input']!=2 or not controls(e,f,raw):return result
            gaps=('setup_potion_controls_unverified',) if any(v[17:22]) else ()
        elif f.page=='DELEGATED' and not f.action_gaps and f.policy_mask==f.supported_actions:
            hand=w['input']==2 and raw.hand_order.active
            if not (hand or w['input']==1 and not w['queue']) or not family.checked_bindings(f,raw,e._source._env,dead,hand):return result
            gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        else:return result
        values=list(result.state.vector)
        for slot in dead:
            i=993+52*slot
            if last.state.vector[i+1]==0:values[i+10:i+52]=[0]*42
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),supported_actions=f.supported_actions,
                               policy_mask=None if gaps else f.supported_actions,action_gaps=gaps)
        return pages._current
    pages._publish=publish;pages._three_shapes=True
    return owner
