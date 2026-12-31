"""Inventory changes may enable a pickup but must keep the same physical rewards and their order."""
from types import SimpleNamespace

from ...shop_range import session as bottles
from ...shop_range.followup import effects


def physical_rewards(values):
    return tuple(tuple(values[j:j+5]) for j in range(322,706,6) if values[j])


def extend(parent):
    def transition(before,action,after):
        issues = parent.audit_transition(before,action,after)
        if before.page not in ('CARD_REWARD','COMBAT_REWARD') or not (70<=action<75 or 105<=action<110):
            return issues
        v,w=before.state.vector,after.state.vector
        discard = action>=105
        slot=action-(105 if discard else 70)
        potion=v[17+slot]
        if not potion or (not discard and potion not in (effects.BREW,bottles.FRUIT)):
            return issues
        if (before.page!=after.page or v[2:16]!=w[2:16] or v[22:26]!=w[22:26]
                or v[32:112]!=w[32:112] or physical_rewards(v)!=physical_rewards(w)
                or bottles.deck(v)!=bottles.deck(w)):
            issues.append(dict(kind='reward_changed_with_belt',expected='same page, physical rewards and other assets',actual=after.page))
        if discard:
            want=list(v[17:22]);want[slot]=0
            if tuple(want)!=w[17:22] or v[:2]!=w[:2]:
                issues.append(dict(kind='wrong_reward_bottle_discard',expected=want,actual=w[17:22]))
        elif potion==bottles.FRUIT and not bottles.HEAL_MODS.intersection(dict(bottles.relics(v))):
            if not bottles.drank(v,w,slot):
                issues.append(dict(kind='reward_juice_hp_or_slot',expected='original maximum HP and physical bottle change',actual=w[:2]))
        return issues
    return SimpleNamespace(audit_frame=parent.audit_frame,audit_transition=transition)
