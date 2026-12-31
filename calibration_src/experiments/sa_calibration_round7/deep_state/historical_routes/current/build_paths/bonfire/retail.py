"""Execute all 35 branches using the independent original game methods and this route's deck."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round7.development_pairs.bonfire_spirits import original
from experiments.sa_calibration_round7 import campaign

P=Path(__file__).resolve().parent


def run():
    observed=campaign.read(P/'DOPPELGANGER.json')
    slots=[row[1] for row in observed['offer_rows']]
    fixture=dict(index=0,cards=observed['original_deck'],slots=slots,resources=[70,81,61])
    ordinary=original.sources.HERE
    class Journal:
        HERE=campaign.HERE
        sha=staticmethod(campaign.sha)
        @staticmethod
        def read(path):
            if path==ordinary/'DECKS.json':return [fixture]
            return campaign.read(path)
        @staticmethod
        def write(path,record):
            if path!=ordinary/'ORIGINAL.json':raise ValueError(path)
            campaign.write(P/'RETAIL.json',record)
    replay=_local_dependencies(original.run,sources=SimpleNamespace(HERE=ordinary,campaign=Journal))
    replay()
    cases=campaign.read(P/'RETAIL.json')['cases']
    assert len(cases)==35 and all(r['position']==i for i,r in zip(slots,cases,strict=True))
    assert [(r['card'],r['hp'],r['maximum']) for r in cases if r['spirit_poop']]==[('Injury',70,81)]
    assert all((r['hp'],r['maximum'])==(91,91) for r in cases if r['card'] in ('Panache','Doppelganger'))
if __name__=='__main__':run()
