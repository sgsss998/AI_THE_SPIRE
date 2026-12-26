"""Replay seven combat incidents, five independent reward records, two original shop forks, eleven regressions and nine originals."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..masked_bandits import baseline,verify as bandits
from ..masked_bandits.loot import verify as rewards
from ..shop_discard import verify as shop,edition as shop_edition,candidate as shop_adapter
from ..combined_hand_and_sear import evidence,suite,edition as parent
from . import campaign,edition,core_entry

SHOP='65d355cc16fb6e2dca3775499d7175bfd9d6908f55254e9c4987614cb6487344'
def signature():
    assert parent.interface_signature().state_sha256=='e2c6ff825fd6820917699e0f4547f5a49464c742e2cb4eb10233ad6477d0f3a2'
    assert shop_edition.interface_signature().state_sha256==SHOP
    return edition.interface_signature().metadata()

def incidents(folder):
    result=[bind(bandits.check,edition=edition)(c) for c in baseline.cases()]
    assert len(result)==7
    parent_rows=campaign.files.read(baseline.HERE/'RESULT.json')['items']
    assert json.loads(json.dumps(result))==parent_rows
    campaign.files.write(folder/'SEVEN_BANDITS.json',dict(signature=signature(),rows=result))

def claims(folder):
    results=[]
    for i,case in enumerate(baseline.cases()):
        if case['index'] not in (2177,2299,4908,5286,6280):continue
        results.append(bind(rewards.check,edition=edition)(case,i))
        if i==0:results.append(bind(rewards.check,edition=edition)(case,i,True))
    assert len(results)==6
    assert json.loads(json.dumps(results))==campaign.files.read(rewards.HERE/'RESULT.json')['branches']
    campaign.files.write(folder/'FIVE_REWARDS.json',dict(signature=signature(),rows=results))

def shop_cases(folder):
    trim=SimpleNamespace(trim=lambda f:shop_adapter.trim(core_entry.trim(f)))
    paired=[bind(shop.original_fork,edition=edition,candidate=trim)(slot) for slot in (0,1)]
    historical=bind(shop.historical,edition=edition,workers=campaign)()
    assert json.loads(json.dumps(paired))==campaign.files.read(shop.HERE/'RESULT.json')['original_forks']
    baseline_shop=campaign.files.read(shop.HERE/'RESULT.json')['historical']
    for k in ('index','seed','actions_to_first_issue','branches','negative_controls'):assert json.loads(json.dumps(historical[k]))==baseline_shop[k]
    assert historical['after']['reason']==baseline_shop['after']['reason'] and historical['after']['floor']==baseline_shop['after']['floor'] and historical['after']['decisions']==baseline_shop['after']['decisions']
    campaign.files.write(folder/'SHOP.json',dict(signature=signature(),paired=paired,historical=historical))

def eleven(folder):
    return bind(evidence.fixed_eleven,edition=edition,campaign=campaign)(folder)

def originals(folder):
    return suite.run(range(1,10),folder/'NINE_ORIGINALS.json',edition.__name__)

def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checks',nargs='+',choices=('bandits','rewards','shop','eleven','originals'))
    parser.add_argument('--output',type=Path,default=campaign.HERE)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    signature()
    for name in args.checks:
        fn=dict(bandits=incidents,rewards=claims,shop=shop_cases,eleven=eleven,originals=originals)[name]
        fn(args.output);print('passed',name,flush=True)
if __name__=='__main__':run()
