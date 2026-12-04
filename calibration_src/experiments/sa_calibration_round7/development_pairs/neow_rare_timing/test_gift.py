"""Pin the settled physical gift and make sure changes to cards or resources fail."""
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import pytest
from experiments.sa_calibration_round7 import campaign,settled_rare_and_boss_income as edition
from experiments.sa_calibration_round7.development_pairs.following_combat.capture import step
from experiments.sa_calibration_round7.development_pairs.neow_rare_timing import candidate

HERE=Path(__file__).parent
SEEDS=(2901815153466194108,54073951,54073952)

def public_cards(frame,ids):
    return [(ids[int(c)-1],int(up)) for c,up in candidate.deck(frame.state.vector)]

@pytest.mark.parametrize('seed',SEEDS)
def test_even_the_early_animation_commits_the_same_card(seed):
    native=campaign.read(HERE/f'RETAIL_{seed}.json')
    game=edition.make_engine(original_sources=())
    api=edition.make_session(game)
    f=api.reset(seed)
    quote=step(api,f,110)
    received=step(api,quote,110)
    deck=public_cards(received,game._source._backend.CARD_IDS)
    original=native['rows'][2]
    assert deck==[(c[0],c[1]) for c in original['deck']]
    assert received.state.vector[:3]==(original['hp'],original['max_hp'],original['gold'])
    assert [i for i,b in enumerate(received.supported_actions) if b]==[110]
    assert native['only_leave'] and native['early_frame']<native['settled_frame']
    assert deck[-1]==tuple(native['settled_card'])
    mapped=step(api,received,110)
    assert public_cards(mapped,game._source._backend.CARD_IDS)==deck

def test_negative_gold_missing_card_bad_upgrade_and_mismatched_physical_receipt():
    game=edition.make_engine(original_sources=())
    api=edition.make_session(game)
    start=api.reset(SEEDS[0])
    before=step(api,start,110)
    after=step(api,before,110)
    raw=game._raw
    for index,new in [(2,raw.state.vector[2]+1),(22,13),(706,8),(733,1)]:
        values=list(raw.state.base);values[index]=new
        forged=replace(raw,state=replace(raw.state,base=tuple(values)))
        with patch.object(game,'_raw',forged),patch.object(game._source,'_current',forged),pytest.raises(ValueError):
            candidate.received(game,before,110,after)
    with patch.object(game._source,'_current',None),pytest.raises(ValueError):
        candidate.received(game,before,110,after)
