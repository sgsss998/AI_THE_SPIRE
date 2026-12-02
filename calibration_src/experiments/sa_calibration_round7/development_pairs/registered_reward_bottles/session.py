"""Keep a physical potion usable while the same reward or card decision remains open."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame, Unsupported, require
from ...advanced_choices import rewards as menus
from ...development_rewards.encounters import chests
from ...ordinary_pairs.reward_inventory.session import GAPS
from ...reward_family.ordinary_belt import unchanged_rewards
from ...shop_range import session as bottles
from ...shop_range.followup import effects
from ...special_loot.session import SpecialLoot

def eligible(holder):
    return isinstance(holder,SpecialLoot) or type(holder) is chests.Chest

def rows(holder):
    if type(holder) is chests.Chest:
        return chests.physical(holder.provider,holder.p)
    return holder._read()

def checked(before,after,slot,initial,final):
    kind=before[17+slot]
    if not unchanged_rewards(before,after,slot):
        return False
    if kind==effects.BREW:
        return effects.check_brew(before,after,slot,initial,final)
    return kind==bottles.FRUIT and initial==final and bottles.drank(before,after,slot)

def consume_options(holder):
    p=holder.p
    env=holder.provider.backend._env
    if (p!=holder.provider.peek() or p.step_count!=holder.core._current.engine_steps
            or tuple(env.observe())!=p.base or rows(holder)!=holder.rows
            or set(dict(bottles.relics(p.base))) & bottles.HEAL_MODS):
        return {}
    answers={}
    bindings={(b.policy_id,b.simulator_id) for b in holder.core._current.action_bindings}
    for slot,kind in enumerate(p.base[17:17+int(p.base[16])]):
        aid,wire=70+slot,50+5*slot
        if (kind not in (effects.BREW,bottles.FRUIT) or aid in holder._actions
                or (aid,wire) not in bindings or not p.mask146[wire] or not env.is_valid(wire)):
            continue
        trial=env.clone()
        initial=effects.reader().streams(env)[0]
        if trial.step(wire) and checked(p.base,tuple(trial.observe()),slot,initial,effects.reader().streams(trial)[0]):
            answers[aid]=slot
    return answers

def attach(holder):
    if hasattr(holder,'_calibrated_reward_bottles'):
        return False
    try:
        if not consume_options(holder):
            return False
    except Unsupported:
        return False
    old_publish,old_step=holder._publish,holder.step

    def publish():
        old_publish()
        payable=consume_options(holder)
        holder._calibrated_reward_bottles=payable
        if not payable:
            return
        for a,slot in payable.items():
            holder._actions[a]=('verified_drink',50+5*slot)
        p=holder.view.policy
        holder.view=Frame(holder.token,replace(p,mask189=tuple(bit or i in payable for i,bit in enumerate(p.mask189)),
                                   unknown_actions=tuple(i for i in p.unknown_actions if i not in payable)))

    def step(action,*,token):
        if action not in holder._calibrated_reward_bottles:
            return old_step(action,token=token)
        require(holder.active and token==holder.token and holder.provider.peek()==holder.p,
                'Expired reward potion action')
        before=holder.p
        slot=holder._calibrated_reward_bottles[action]
        env=holder.provider.backend._env
        initial=effects.reader().streams(env)[0]
        physical=holder.rows
        state=holder.core._current
        holder.active=False
        holder.core.step(action,frame_id=state.frame_id,action_version=state.action_version)
        holder.p=holder.provider.peek()
        require(holder.p.step_count==before.step_count+1 and
                checked(before.base,holder.p.base,slot,initial,effects.reader().streams(env)[0]),
                'Drinking changed unexpected resources or random streams')
        current=rows(holder)
        require([r[:5] for r in physical]==[r[:5] for r in current],'Unclaimed reward changed order or identity')
        holder.rows=current
        holder.active=True
        holder._publish()
        return holder.frame()

    holder._publish=publish
    holder.step=step
    publish()
    return True

def install(engine):
    if getattr(engine,'_verified_reward_bottles',False):
        return engine
    owner=engine._inner.delegate
    previous=owner._capture
    def capture(source):
        f=previous(source)
        h=owner._reward
        if (f.page in ('CARD_REWARD','COMBAT_REWARD') and eligible(h) and getattr(h,'active',False)
                and set(f.action_gaps) & GAPS and not (set(f.action_gaps)-GAPS)
                and attach(h)):
            return previous(source)
        return f
    owner._capture=capture
    engine._verified_reward_bottles=True
    return engine

def project(f,e):
    if f.page not in ('CARD_REWARD','COMBAT_REWARD') or set(f.action_gaps)-GAPS:
        return f
    h=e._inner.delegate._reward
    if not hasattr(h,'_calibrated_reward_bottles') or not h.active or h.frame().policy.unknown_actions:
        return f
    v=f.state.vector
    if h.p!=h.provider.peek() or h.p.step_count!=f.engine_steps or h.p.base[16:22]!=v[16:22]:
        return f
    if type(h) is chests.Chest:
        if rows(h)!=h.rows or f.page!='COMBAT_REWARD':
            return f
        expected=[(k,n,h.linked if k==5 else 0,0,0,1) for k,n in h.rows if k!=6]
    else:
        expected=menus.vouchers(f,h)
    shown=[v[j:j+6] for j in range(322,706,6) if v[j] and not v[j+4]]
    if shown!=expected:
        return f
    rights=set(range(110,110+len(shown))) | {177 if f.page=='CARD_REWARD' else 171}
    for j,kind in enumerate(v[17:17+int(v[16])]):
        if not kind:
            continue
        if kind not in bottles.POTION_IDS:
            return f
        rights.add(105+j)
        if kind in bottles.OUTSIDE:
            rights.add(70+j)
    if rights==set(h._actions)=={i for i,bit in enumerate(f.supported_actions) if bit}:
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
