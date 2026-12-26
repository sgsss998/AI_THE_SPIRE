"""Use one public edition for the verified Sentry, Hexaghost and summoned-dagger interactions."""
from ..registered_dagger_roster.integration import wrap as with_roster
from ..registered_hexaghost_reward.candidate import wrap as with_reward
from ..registered_sentry_boundary.predator import edition as sentries

reward = with_reward(sentries)
reward.parent_edition = sentries
runtime = with_roster(reward)
make_engine = runtime.make_engine
make_session = runtime.make_session
interface_signature = runtime.interface_signature
checks = runtime.checks
