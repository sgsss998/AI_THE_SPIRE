from copy import deepcopy
from types import SimpleNamespace
from . import probe,rules,session
from ... import campaign

def point(snapshot):
    v=[0]*1253
    v[:3]=snapshot['cash_hp'];v[17:22]=snapshot['belt'];v[898:908]=snapshot['resources']
    for name,amount in snapshot['player'].items():v[rules.FIELD[name]]=amount
    for i,actor in enumerate(snapshot['raw_rows']):v[993+52*i:1045+52*i]=actor
    return session.Position(SimpleNamespace(state=SimpleNamespace(vector=tuple(v))),tuple(deepcopy(snapshot['rows']['rows'])),
                            tuple(tuple(tuple(c) for c in pile) for pile in snapshot['piles']),tuple(snapshot['shuffle_words']))

def test_real_physical_branch_guards():
    states=campaign.read(probe.HERE/'STATES.json')
    for mechanism,source in zip((rules.theft_explosion,rules.poisoned_turn,rules.spray),states,strict=True):
        before=point(source['before']);after=point(source['after'])
        assert mechanism(before,after,source['action'])
        assert not mechanism(before,after,171)
        after.actors[-1]['hp']+=1
        assert not mechanism(before,after,source['action'])
    source=states[1];before=point(source['before']);after=point(source['after'])
    flipped=tuple(reversed(after.cards[0]))
    after.cards=(flipped,)+after.cards[1:]
    assert not rules.poisoned_turn(before,after,170)

def test_original_callbacks_and_all_public_clones():
    source=campaign.read(probe.HERE/'ORIGINAL.json')
    rows=source['directed_callbacks']
    assert ['ANGER','HP_LOSS','0'] in rows and ['BLAST','49','1','49'] in rows and ['SPRAY','2','4','6'] in rows
    report=campaign.read(probe.HERE/'RESULT.json')
    assert report['model_state']==3439 and report['model_actions']==224
    assert [r['checked_all_physical_branches'] for r in report['branches']]==[7,9,1]
    for item in report['branches']:
        assert set(item['public_to_physical'].values())=={r['physical'] for r in item['branches']}
        assert all(r['source']!=r['after_public_sha256'] for r in item['branches'])
    last=report['branches'][-1]['condition']['monsters']
    assert last[2]['hp']==9 and last[2]['public_powers']['STRENGTH']==4
    assert last[3]['hp']==0 and last[3]['public_powers']['STRENGTH']==6
    assert all(r['original_prefix_matches'] and r['repeat']['matched'] for r in report['full_campaign_replays'])
