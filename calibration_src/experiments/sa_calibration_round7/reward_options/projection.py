"""Prove the full menu from the live reward inventory, its ordering and original potion rights."""
from dataclasses import replace
from ..reward_family import certified
from ..shop_range.session import OUTSIDE,POTION_IDS
from ..special_loot.session import card_groups

def valid(f,owner):
    v=f.state.vector;p=owner.p
    if owner.provider.peek()!=p or p.step_count!=f.engine_steps or not owner.active:return False
    shown=[v[k:k+6] for k in range(322,706,6) if v[k] and not v[k+4]]
    if any(r[-1]!=1 for r in shown):return False
    if type(owner) is certified.Treasure:
        if f.page!='COMBAT_REWARD' or owner.selecting:return False
        rid=next((n for k,n in owner.rows if k==2),0)
        want=[(k,n,rid if k==5 else 0,0,0,1) for k,n in owner.rows if k!=6]
    else:
        physical=owner._read()
        if physical!=owner.rows:return False
        if owner.bundle is None:
            if f.page!='COMBAT_REWARD':return False
            want=[(*r[:5],1) for k in (4,2,3) for r in physical if r[0]==k]
            want+=[(15,0,0,g,0,1) for g in card_groups(physical)]
        else:
            if f.page!='CARD_REWARD':return False
            want=[r for r in physical if r[0]==1 and r[3]==owner.bundle]
    if shown!=want:return False
    rights={110+j for j in range(len(want))}|{171 if f.page=='COMBAT_REWARD' else 177}
    for j,item in enumerate(v[17:17+int(v[16])]):
        if not item:continue
        if item not in POTION_IDS:return False
        rights.add(105+j)
        if item in OUTSIDE:rights.add(70+j)
    keys={i for i,y in enumerate(f.supported_actions) if y}
    return not owner.frame().policy.unknown_actions and rights==keys==set(owner._actions)

def project(f,engine):
    if f.page not in ('CARD_REWARD','COMBAT_REWARD') or f.action_gaps!=('native_reward_legal_oracle_partial',):return f
    owner=engine._inner.delegate._reward
    if type(owner) in (certified.Elite,certified.Treasure) and valid(f,owner):
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
