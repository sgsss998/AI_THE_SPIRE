"""Offer the full physical menu for a settled spore kill followed by basic Silent cards."""
from dataclasses import replace
from experiments.natural_death_parity193 import session as spores
from ..following_combat.session import CARDS,decision_pages
from ...death_family import session as battle
BASICS={CARDS[k]+1 for k in ('DEFEND_GREEN','SURVIVOR','STRIKE_GREEN')}
def install_engine(e):return e
def verify(f,raw,w,env,slot):
    v=f.state.vector
    if (f.done or f.page!='DELEGATED' or f.action_gaps or f.supported_actions!=f.policy_mask or v[4:10]!=(1,20,9,1,5,0) or
            v[spores.VULNERABLE]!=2 or any(v[17:22]) or w['physical_order']!=[0,1] or w['alive']!=1 or
            w['steps']!=f.engine_steps or w['input']!=1 or not w['undecided'] or not w['in_battle'] or
            any(w[k] for k in ('over','queue','card_queue','turn_ended','end_queued','has_horn','has_specimen'))):return False
    m,n=w['rows'][slot],w['rows'][1-slot]
    if (m['id']!='FUNGI_BEAST' or m['hp'] or m['targetable'] or n['id']!='SPIKE_SLIME_M' or not n['targetable'] or
            m['powers'].get('SPORE_CLOUD')!=2 or any(z[k] for z in (m,n) for k in ('half_dead','escaping','will_escape'))):return False
    if not battle.checked_bindings(f,raw,env,{slot},False):return False
    for a,on in enumerate(f.supported_actions):
        if not on or a==170:continue
        if not 0<=a<60 or v[1253+6*(a%10)] not in BASICS:return False
    return True
def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing;tracking=None;body=None
    def publish(f):
        nonlocal tracking,body
        before=pages._source;previous,tracking=tracking,None;out=parent(f);raw=back._raw
        v=out.state.vector
        if body:
            floor,step,index,maximum=body
            at=993+52*index
            if v[3]!=floor or v[at]!=spores.FUNGI or tuple(v[at+1:at+7])!=(0,maximum,0,1,0,0):body=None
            elif f.engine_steps>step:
                # The previous public action was accepted on the completed spore effect.
                # Present only still-active powers after the next input on this same dead object.
                projected=list(v);projected[at+10:at+52]=[0]*42
                out=pages._current=replace(out,state=replace(out.state,vector=tuple(projected)))
        if raw is not back._source._current or raw.engine_steps!=f.engine_steps or f.state.vector[5:8]!=(20,9,1):return out
        a=getattr(pages,'_last_action',None);seed=getattr(pages,'_spore_receipt',None)
        live=(previous and before is previous[0] and type(a) is int and a in previous[1] and
              before.engine_steps+1==f.engine_steps and before.state.vector[3:10]==f.state.vector[3:10] and before.state.vector[902]==f.state.vector[902])
        if seed and out.action_gaps==('spore_full_mask_unverified',):slot=seed[0]
        elif live and out.action_gaps in [('death_boundary_unknown',),(),('spore_full_mask_unverified',)]:slot=previous[2]
        else:return out
        w=battle.r3.ordinary.observer().inspect(back._source._env)
        if not verify(f,raw,w,back._source._env,slot):return out
        if not body:
            body=(v[3],f.engine_steps,slot,w['rows'][slot]['max'])
        pages.phase=battle.r3.phase.CLEAR
        out=pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        tracking=(f,{n for n,v in enumerate(f.supported_actions) if v},slot)
        return out
    pages._publish=publish
    return owner
