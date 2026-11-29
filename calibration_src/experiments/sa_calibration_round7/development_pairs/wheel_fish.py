"""Rerun the recorded wheel, boss purse and seeded physical combat checks through the same interface."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import campaign,verified_wheel_and_fish as edition
from ..deep_state.historical_routes.current.fish import verify as boss
from ..deep_events.wheel_relics import verify as event
from ..ordinary_pairs import verify_effects

def main():
    replay=bind(event.trial,candidate=SimpleNamespace(wrap=lambda parent:edition))
    wheel=[replay(option) for option in (True,False)]
    assert all(v['continued']['terminal'] and v['continued']['floor']==22 for v in wheel)
    path=boss.read(boss.HERE.parent/'1718091506-baseline.json')
    fish=[bind(boss.branch,candidate=edition)(path,case['semantic']) for case in boss.read(boss.HERE/'RESULT.json')['branches']]
    cases=[bind(verify_effects.test,candidate=edition)(n) for n in (*verify_effects.SLIMES,*verify_effects.HORNS)]
    campaign.write(campaign.HERE/'development_pairs'/'WHEEL_FISH.json',dict(edition=edition.interface_signature().metadata(),
                   wheel=wheel,boss=fish,combat=cases))
    print(len(wheel),len(fish),sum(len(r['branches']) for r in cases),flush=True)
if __name__=='__main__':main()
