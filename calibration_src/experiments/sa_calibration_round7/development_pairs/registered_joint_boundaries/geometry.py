"""Translate only through the parent layout signed by each optional rule."""
from ..registered_dagger_roster.integration import geometry_for
from ..registered_sentry_boundary.predator import geometry as sentries
from . import edition

reward_layout = geometry_for(edition.reward, sentries)
layout = geometry_for(edition.runtime, reward_layout)
for_runtime, using, describe = layout.for_runtime, layout.using, layout.describe
signature, current, smoke_offset, tail = layout.signature, layout.current, layout.smoke_offset, layout.tail
