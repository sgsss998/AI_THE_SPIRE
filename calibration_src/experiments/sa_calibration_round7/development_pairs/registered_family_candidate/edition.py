"""Publish the Slime Boss, reward-potion and hand-selection rules on one registered parent."""
from ..registered_joint_boundaries import edition as parent
from ..registered_slime_split_family.core_entry import wrap as slime_rule
from ..registered_reward_bottles.candidate import wrap as reward_rule
from ..registered_hand_bottle_rules.edition import wrap as smoke_rule

slime = slime_rule(parent)
slime.parent_edition = parent
reward = reward_rule(slime)
reward.parent_edition = slime
runtime = smoke_rule(reward)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
