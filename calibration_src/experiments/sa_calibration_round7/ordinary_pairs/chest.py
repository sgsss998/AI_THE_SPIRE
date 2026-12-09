"""Use the linked blue-key chest rules with a zero-initialized Incense Burner."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..reward_options import legacy_chests as old

BURNER=old.rid('INCENSE_BURNER')
checked=bind(old.checked,COUNTERS={BURNER:1})

class Burner(old.core.Treasure):
    __init__=bind(old.core.Treasure.__init__,PAYLOAD={BURNER})
    _publish=bind(old.core.Treasure._publish,receipt=checked)
    step=bind(old.core.Treasure.step,receipt=checked)

def install(engine):
    owner=engine._inner.delegate;previous=owner._capture
    def capture(frame):
        before=owner._prior;result=previous(frame)
        if type(owner._reward) not in (old.ChestRewards,old.InkBottleChest) or not old.core.opened(before,frame):
            return result
        try:owner._reward=Burner(owner._provider,owner._delegate)
        except Unsupported:return result
        return previous(frame)
    owner._capture=capture
    return engine
