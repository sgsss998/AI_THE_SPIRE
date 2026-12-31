"""Cross-replay the exact registered inputs against the subsequent published engine."""
from . import survey
from ..following_combat.capture import replay
from ... import returned_shop_and_card_identity as later

def run():
    cases = survey.campaign.read(survey.HERE / 'ROUTES.json')['cases']
    comparisons = []
    for item in cases:
        i = item['index']
        case = survey.campaign.read(survey.HERE / 'cases' / f'{i}.json')
        e, _, f = replay(later, case['job'], case['prefix'])
        rows = survey.state(e, f)['rows']['rows']
        physical = [(m['id'], m['hp'], m['max'], m['block'], m['powers']) for m in rows]
        old_rows = case['frames'][-1]['after']['rows']['rows']
        original = [(m['id'], m['hp'], m['max'], m['block'], m['powers']) for m in old_rows]
        comparisons.append(dict(index=i, seed=case['job']['seed'], actions=len(case['prefix']),
                                identical_raw_actors=physical==original, cause=list(f.action_gaps),
                                legal=[j for j, ok in enumerate(f.supported_actions) if ok]))
        print(i, comparisons[-1]['identical_raw_actors'], len(comparisons[-1]['legal']), flush=True)
    survey.campaign.write(survey.HERE / 'OVERLAP.json',
                          dict(build=later.__name__, signature=later.interface_signature().state_sha256,
                               cases=comparisons))
if __name__ == '__main__':
    run()
