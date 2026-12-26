from pathlib import Path
from ..gremlin_leader.original import execute
from experiments.ordinary_reward_hooks193.audit import RETAIL
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent


def run():
    classes=('powers.StasisPower','cards.CardGroup','cards.green.AThousandCuts','cards.colorless.Discovery',
             'unlock.UnlockTracker','helpers.CardLibrary','actions.common.MakeTempCardInHandAction','actions.common.MakeTempCardInDiscardAction')
    output=execute(HERE/'RetailStasis.java','RetailStasis',classes)
    rows=[line.split('\t')[1:] for line in output.splitlines() if line.startswith('RETURN\t')]
    assert len(rows)==4
    write(HERE/'RETAIL_STASIS.json',dict(sha256=RETAIL,original_method='StasisPower.onDeath',
          checks='The queued action carries the captured object by reference and requests the same UUID.',cases=rows))
if __name__=='__main__':run()
