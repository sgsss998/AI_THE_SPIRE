"""Restore end turn after a verified Secret Technique pickup resolves Choked on a Fungi Beast."""
from dataclasses import replace
from ...combat_edges.campaign_stops.skills import session as skill
from ...death_family import session as combat
from ..following_combat.session import decision_pages
from ..registered_battle_offer_belt.spores import FUNGI, VULNERABLE

RING=combat.schema()['enums']['RelicId']['RING_OF_THE_SNAKE']+1
def original_pair(world):
    if world['physical_order']!=[0,1] or len(world['rows'])!=2 or not world['in_battle'] or not world['undecided']:
        return False
    if any(world[k] for k in ('card_queue','turn_ended','end_queued','over','has_horn','has_specimen')):
        return False
    first,second=world['rows']
    return (all(r['id']=='FUNGI_BEAST' and not any(r[k] for k in ('half_dead','escaping','will_escape','block')) for r in (first,second))
            and first['powers']=={'CHOKED':3,'SPORE_CLOUD':2} and second['powers']=={'SPORE_CLOUD':2}
            and second['hp']>0 and second['targetable'])

def capture(back,frame):
    raw=back._raw;env=back._source._env;v=frame.state.vector
    if (frame.action_gaps or frame.policy_mask!=frame.supported_actions or
        v[5:8]!=(20,9,1) or v[16]!=2 or any(v[17:22]) or v[23]!=1 or v[32]!=RING
        or v[901]!=0 or v[VULNERABLE] or v[993]!=FUNGI or v[1045]!=FUNGI):return
    menu=getattr(back,'_r7_skill_grid',None)
    if not menu or raw is not menu[0] or raw is not back._source._current or raw.engine_steps!=frame.engine_steps:return
    w=combat.r3.ordinary.observer().inspect(env)
    if not original_pair(w) or (w['input'],w['alive'],w['queue'])!=(2,2,2) or w['rows'][0]['hp']!=2 or not w['rows'][0]['targetable']:return
    if len(menu[2])!=5 or {i for i,on in enumerate(frame.supported_actions) if on}!=set(range(110,115)):return
    names=back._source._backend.CARD_IDS
    if [names[menu[1][2][pos][0]-1] for pos in menu[2]]!=['Defend_G','Expertise','Defend_G','Defend_G','Defend_G']:return
    return frame,env.clone(),menu[1],menu[2],w

def install_engine(engine):return engine

def install(owner):
    pages=decision_pages(owner);old=pages._publish;pending=None
    def show(f):
        nonlocal pending
        before=pages._source;proof,pending=pending,None
        out=old(f);back=pages._backing
        if f.page==skill.GRID:
            pending=capture(back,f)
            return out
        if (not proof or before is not proof[0] or f.done or f.page!='DELEGATED' or f.action_gaps or
            f.policy_mask!=f.supported_actions or out.action_gaps!=('death_boundary_unknown',)):return out
        action=getattr(pages,'_last_action',None);after=f.state.vector;prior=before.state.vector
        if action not in range(110,115) or f.engine_steps!=before.engine_steps+1 or prior[3:10]!=after[3:10]:return out
        if prior[:3]!=after[:3] or prior[898:903]!=after[898:903] or after[VULNERABLE]!=2:return out
        env=back._source._env;raw=back._raw
        if raw is not back._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=after[993:1253]:return out
        if {i for i,b in enumerate(f.supported_actions) if b}!={170} or not combat.checked_bindings(f,raw,env,{0},False):return out
        _,trial,cards,slots,earlier=proof
        world=combat.r3.ordinary.observer().inspect(env)
        if not original_pair(world) or (world['input'],world['alive'],world['queue'])!=(1,1,0):return out
        if world['rows']!=[dict(earlier['rows'][0],hp=0,targetable=False),earlier['rows'][1]]:return out
        hand,discard,draw,*rest=cards;pos=slots[action-110];now=skill.previous.cards(back)
        if now[0]!=hand+(draw[pos],) or now[1]!=discard or now[2]!=draw[:pos]+draw[pos+1:]:return out
        eid=81+action-110
        if not trial.is_valid(eid) or not trial.step(eid) or tuple(trial.observe())!=tuple(env.observe()):return out
        if combat.r3.ordinary.observer().inspect(trial)!=world:return out
        pages.phase=combat.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=show
    return owner
