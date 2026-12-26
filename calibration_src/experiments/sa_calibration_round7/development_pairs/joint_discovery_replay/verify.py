"""Recheck the integrated rules on their previously registered physical decision sequences."""
from pathlib import Path
from types import SimpleNamespace
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..discovery_after_casualty import branches
from ..masked_bandits import baseline, verify as bandits
from ..masked_bandits.loot import verify as mask
from ..ectoplasm_elite_claims import paired
from ..three_key_endgame import compare
from ..combined_hand_and_sear import suite, evidence
from . import campaign, edition


def check_offers(folder):
    sign=edition.interface_signature().state_sha256
    expected=campaign.files.read(branches.HERE/'BRANCHES.json')['results']
    def save(path,data):
        assert json.loads(json.dumps(data['results']))==expected
        campaign.files.write(folder/'OFFERS.json',dict(signature=sign,results=data['results']))
    observer=SimpleNamespace(read=campaign.files.read,write=save)
    bind(branches.run,at=bind(branches.at,edition=edition),edition=edition,campaign=observer)()


def check_twins(folder):
    def save(path,data):
        assert not data['issues'] and data['steps']==21 and data['fields']==262
        campaign.files.write(folder/'TERMINAL51.json',dict(signature=edition.interface_signature().state_sha256,**data))
    observer=SimpleNamespace(read=campaign.files.read,sha=campaign.files.sha,write=save)
    bind(compare.run,edition=edition,campaign=observer)()


def check_claims(folder):
    rows=[paired.run(name,edition) for name in ('cash_key_settled','bowl','egg')]
    campaign.files.write(folder/'CLAIMS.json',dict(signature=edition.interface_signature().state_sha256,rows=rows))


def check_bandits(folder):
    origin=next(c for c in baseline.cases() if c['index']==2177)
    incident=bind(bandits.check,edition=edition)(origin)
    pos=next(i for i,c in enumerate(baseline.cases()) if c['index']==2177)
    loot=bind(mask.check,edition=edition)(origin,pos)
    campaign.files.write(folder/'BANDITS.json',dict(signature=edition.interface_signature().state_sha256,incident=incident,loot=loot))


def check_old(folder):
    bind(evidence.fixed_eleven,edition=edition,campaign=campaign)(folder)
    suite.run(range(1,10),folder/'ORIGINAL9.json',edition.__name__)


def main():
    import argparse
    funcs={'offers':check_offers,'twins':check_twins,'claims':check_claims,'bandits':check_bandits,'old':check_old}
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checks',nargs='+',choices=funcs)
    parser.add_argument('--output',type=Path,default=campaign.HERE)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    for name in args.checks:funcs[name](args.output)
if __name__=='__main__':main()
