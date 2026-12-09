"""Restore the original choices after a Strike kills a strengthened Fungi Beast beside Spike Slime."""
from dataclasses import replace
from experiments.natural_death_parity193 import session as spores
from ..following_combat.session import CARDS, decision_pages
from ...death_family import session as battle

FUNGI = spores.FUNGI
SPIKE = battle.MONSTERS['SPIKE_SLIME_M'] + 1
STRIKE = CARDS['STRIKE_GREEN'] + 1
DEFEND = CARDS['DEFEND_GREEN'] + 1
BLADE = CARDS['BLADE_DANCE'] + 1
SHIV = CARDS['SHIV'] + 1
REFLEX = CARDS['REFLEX'] + 1
ALLOWED = {STRIKE, DEFEND, BLADE, SHIV}
def install_engine(engine):
    return engine

def registered(before, frame, action, receipt):
    if before is None or not receipt or receipt[0]!=0 or not isinstance(action,int) or not 10<=action<20:
        return False
    old,v=before.state.vector,frame.state.vector
    if old[1253+6*(action%10)]!=STRIKE or old[993:996]!=(FUNGI,6,24) or v[3:10]!=old[3:10]:
        return False
    if v[993:1000]!=(FUNGI,0,24,0,1,0,0) or v[1045]!=SPIKE or not v[1051] or any(v[1097:1253]):
        return False
    powers=v[1003:1045]
    return (powers[11]==5 and powers[27]==2 and sum(bool(n) for n in powers)==2
            and v[spores.VULNERABLE]==2 and not any(v[17:22])
            and tuple(v[1253+6*i] for i in range(4))==(BLADE,DEFEND,DEFEND,REFLEX)
            and not v[1253+6*4])

def install(owner):
    pages=decision_pages(owner)
    if getattr(pages,'_registered_blade_spore',False):
        return owner
    parent=pages._publish; back=pages._backing; tracking=None
    def publish(frame):
        nonlocal tracking
        before=pages._source
        out=parent(frame)
        v=frame.state.vector
        if (out.page!='DELEGATED' or frame.done or v[5:8]!=(20,9,1)
                or back._raw is not back._source._current or back._raw.engine_steps!=frame.engine_steps):
            tracking=None
            return out
        if out.action_gaps==('spore_full_mask_unverified',) and registered(before,frame,pages._last_action,getattr(pages,'_spore_receipt',None)):
            tracking=(v[3],v[902],tuple(v[993:1000]),tuple(v[1003:1045]))
        if not tracking:
            return out
        floor,turn,head,powers=tracking
        if v[3]!=floor or tuple(v[993:1000])!=head or not v[1051] or v[1045]!=SPIKE:
            tracking=None
            return out
        if v[902]>turn:
            # The desktop game removes both temporary corpse icons by the new turn.
            vector=list(out.state.vector);vector[1003:1045]=[0]*42
            return replace_current(pages,out,vector)
        env=back._source._env
        if (v[902]!=turn or frame.action_gaps or frame.policy_mask!=frame.supported_actions
                or out.action_gaps not in ((),('spore_full_mask_unverified',),('death_boundary_unknown',))):
            return out
        w=battle.r3.ordinary.observer().inspect(env)
        if (w['steps']!=frame.engine_steps or not w['undecided'] or w['input']!=1 or not w['in_battle']
                or w['physical_order']!=[0,1] or w['alive']!=1 or any(w[k] for k in ('turn_ended','end_queued','queue','card_queue','has_horn','has_specimen','over'))
                or w['rows'][0]['powers']!={'STRENGTH':5,'SPORE_CLOUD':2}
                or not battle.checked_bindings(frame,back._raw,env,{0},False)):
            return out
        offered=[a for a,on in enumerate(frame.supported_actions) if on]
        if any(a!=170 and not (0<=a<60 and v[1253+6*(a%10)] in ALLOWED) for a in offered):
            return out
        pages.phase=battle.r3.phase.CLEAR
        vector=list(out.state.vector);vector[1003:1045]=powers
        out=replace_current(pages,out,vector)
        pages._current=replace(out,supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._registered_blade_spore=True
    return owner

def replace_current(pages,current,vector):
    pages._current=replace(current,state=replace(current.state,vector=tuple(vector)))
    return pages._current
