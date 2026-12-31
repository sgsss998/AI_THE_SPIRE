"""Cross-check an altered original chest with a cloned native grid at full HP."""
from tempfile import TemporaryDirectory
from experiments.action193_grid.session import witness
from . import capture,edition,verify

def run():
    folder=capture.HERE
    case=capture.campaign.read(folder/'CASE_1178.json')
    original=capture.campaign.read(folder/'ASTRO_parasite.json')
    assert original['source']==verify.RETAIL and original['peer_sha256']==capture.campaign.sha(folder/'astrolabe_peer.py')
    e,_,_=capture.replay(edition,case['job'],case['actions'])
    env=e._source._env.clone();names=list(e._source._backend.CARD_IDS)
    with TemporaryDirectory() as temp:control=verify.build(temp,folder/'controlled_rng.cpp','_r7_astro_counterfactual')
    assert control.replace_curse_for_fixture(env,18,names.index('Doubt'),names.index('Parasite'))
    observed=[]
    for i,position in enumerate([18,2,1]):
        before=tuple(env.observe());receipt=original['rows'][i+1]
        assert before[:3]==(receipt['hp'],receipt['max_hp'],receipt['gold'])
        live=witness().describe(env)
        remaining=[row[2] for row in live['rows']]
        assert set(remaining)==set(receipt['shown'])-set(receipt['selected'])
        physical=remaining.index(position)
        assert live['rows'][physical][0]==names.index(receipt['deck'][position][0])
        assert env.is_valid(81+physical) and env.step(81+physical)
        observed.append(dict(position=position,selected_card=receipt['deck'][position][0],remaining=remaining))
    raw=tuple(env.observe());final=original['rows'][-1]
    assert raw[:4]==(final['hp'],final['max_hp'],final['gold'],final['floor'])
    assert raw[:2]==(75,75)
    assert [(names[k-1],n) for k,n in capture.items.deck(raw)]==[tuple(c[:2]) for c in final['deck']]
    assert verify.words(verify.observer().audit(env)['all_rng'][6])==tuple(final['rng'])
    capture.campaign.write(folder/'PARASITE.json',dict(signature=edition.interface_signature().state_sha256,
        original=capture.campaign.sha(folder/'ASTRO_parasite.json'),native_choices=observed,start_hp=78,end_hp=75,
        end_max_hp=75,gold=int(raw[2]),end_deck=[c[:2] for c in final['deck']],end_rng=final['rng']))
    print(78,75,flush=True)

if __name__=='__main__':run()
