"""Reconstruct the old and 343 routes to the actual Library state, card order, and existing bottle reference."""
import gzip
import json
from pathlib import Path
from ..registered_library_effects import source as prior
from ..registered_bottled_adventurer import candidate as adventurer
from ..registered_combat_and_merchant_gifts import edition
from ..registered_343_reward_origins import capture as roots
from ...linked_loot import bottle

HERE=Path(__file__).resolve().parent
files=prior.campaign
current=adventurer.wrap(edition)

def capture(module,job,actions):
    e,s,f=prior.city.replay(module,job,actions[:-1])
    env=e._source._env
    v=f.state.vector
    assert f.page=='DELEGATED' and v[9]==prior.city.library.EVENT['THE_LIBRARY'] and actions[-1]==110
    initial=prior.city.library.reader().random_state(env)
    before=prior.city.capture.snapshot(e,f)
    objects=bottle.observer().deck(env)
    g=prior.city.step(s,f,actions[-1])
    after=prior.city.capture.snapshot(e,g)
    names,expected=prior.city.library.expected(initial)
    final=prior.city.library.reader().random_state(env)
    offers=[[d['card_identity']['native_id'],int(d['parameters'][1])] for d in e._raw.choice_metadata['choices']]
    assert g.page=='GRID_UNVERIFIED' and len(offers)==20 and [x[0] for x in offers]==list(names) and tuple(expected)==tuple(final)
    refs=[j+1 for j,c in enumerate(objects) if c[3]]
    return dict(stats=list(v[:5]),keys=list(v[12:15]),deck=before['deck'],belt=before['belt'],refs=refs,
                held=[[prior.city.previous.relic_class(name),counter] for name,counter in before['relics']],
                relics=before['relics'],rng=list(initial),end=list(final),offers=offers,physical=after['physical'],
                old_public=after['public'],old_gaps=after['gaps'],before_packet=before['packet'],after_packet=after['packet'],
                card_objects=objects,items_before=[int(x) for x in v[17:22]])
def run():
    archive=roots.HERE.parent/'registered_bottled_adventurer'
    path=archive/'ROUTE_3934.json.gz';row=json.loads(gzip.decompress(path.read_bytes()))
    job=files.read(archive/'INPUT_3934.json')['job']
    a=row['actions'];assert len(a)==353
    first=capture(adventurer,job,a)
    second=capture(current,job,a)
    assert first==second
    output=dict(index=3934,job=job,inputs=a,source_route=files.sha(path),signature_343=edition.interface_signature().state_sha256,
                existing_candidate=adventurer.interface_signature().state_sha256,**second)
    files.write(HERE/'SOURCE_3934.json',output)
    print(output['held'],output['belt'],output['refs'],output['stats'],output['offers'],flush=True)
if __name__=='__main__':run()
