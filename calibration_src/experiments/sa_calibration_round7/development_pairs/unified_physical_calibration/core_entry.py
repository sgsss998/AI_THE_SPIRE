"""Signed physical rules on the 3430-coordinate core, before the process and card extensions."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace

from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..floor_ten_shop import core_entry as parent
from ..joint_death_cases import candidate as split
from ..incense_elite_reward import candidate as incense
from ..mushroom_discard_picker import candidate as picker
from ..mushroom_discard_picker.reward import core_entry as mushroom_rewards
from ..act_two_registered_grids import core_entry as city
from ..registered_permanent_grids import core_entry as astrolabe
from ..act_four_edits import session as fourth
from ..act_four_edits.training_check import compact
from ..act_four_edits.rebirth import session as rebirth

TAG = '+unified-physical-calibration-v1'
SOURCES = tuple('development_pairs/unified_physical_calibration/'+name for name in
                ('core_entry.py', 'process_entry.py', 'map_entry.py', 'panache_entry.py', 'edition.py'))
RULES = (parent.TAG, split.TAG, incense.TAG, picker.TAG, mushroom_rewards.TAG, city.TAG, astrolabe.TAG,
         fourth.TAG, compact.TAG, rebirth.TAG)
LATE = fourth.TAG + compact.TAG + rebirth.TAG

def wrap(base):
    """Add these verified rules to a floor-ten-shop compatible core with no existing copies."""
    narrow = city.wrap(mushroom_rewards.wrap(picker.wrap(incense.wrap(split.wrap(base)))))
    narrow = astrolabe.wrap(narrow)
    installed = rebirth.wrap(compact.wrap(narrow))

    def verify_label(frame, stamped):
        text = frame.state.state_version
        tags = (*RULES, TAG) if stamped else RULES
        if ((not stamped and TAG in text) or (LATE + (TAG if stamped else '')) not in text or
            any(text.count(t) != 1 for t in tags) or sorted(tags, key=text.index) != list(tags)):
            raise ValueError('Physical rules are absent, repeated or out of order')
        return text

    class Public(Session):
        def project(self, frame):
            text = verify_label(frame, False)
            return replace(frame, state=replace(frame.state, state_version=text + TAG))

    def make_session(engine=None):
        engine = installed.make_engine() if engine is None else engine
        return Public(installed.make_session(engine), engine)

    def old(frame):
        name = verify_label(frame, True).replace(LATE + TAG, '')
        return replace(frame, state=replace(frame.state, state_version=name))

    @lru_cache
    def signature():
        return version(installed.interface_signature(), make_session, TAG, SOURCES)

    checks = SimpleNamespace(audit_frame=lambda f: narrow.checks.audit_frame(old(f)),
        audit_transition=lambda b, a, f: narrow.checks.audit_transition(old(b), a, old(f)))
    return SimpleNamespace(__name__=__name__, __file__=__file__, make_engine=installed.make_engine,
                           make_session=make_session, interface_signature=signature, checks=checks)

core = wrap(parent)
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
