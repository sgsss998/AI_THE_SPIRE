"""Recover the original pre-chest pools and actual bound permanent cards for another three Calling Bell rooms."""
import sys
from pathlib import Path
from ..registered_following_reward_origins import collect
from ..registered_rooms_and_boss_gifts import edition
from ..registered_boss_bell_gifts.source import files,elite,earlier
from ...linked_loot import bottle

HERE=Path(__file__).resolve().parent
CASES=(2267,5980,7054)
def capture(i):
    where,=collect.HERE.glob(f'*_{i}.json')
    src=files.read(where);seq=src['route_actions'];job=src['job']
    e,s,f=elite.loot.replay(edition,job,seq[:-32]);opening=boss=None
    for move in seq[-32:]:
        if f.page=='COMBAT_REWARD' and f.state.vector[3]==16 and move==171:
            opening=earlier.snap(e,f)
            opening['bottled']=[j for j,c in enumerate(bottle.observer().deck(e._source._env)) if c[3]]
        if f.page=='BOSS_RELIC_PICKER' and e._raw.packet_sha256==src['entry']['physics']:
            boss=earlier.snap(e,f)
        f=elite.loot.step(s,f,move)
    assert opening and boss and f.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==src['after']['physics']
    assert not src['same_physical_as_old47'] and opening['bottled']==src['entry']['bottles']
    d=dict(index=i,job=job,inputs=seq,source=files.sha(where),old_signature=src['signature'],
        reference_edition=edition.__name__,reference_signature=edition.interface_signature().state_sha256,
        old_route=src['registered_source_sha256'],opening=opening,boss=boss,after_bell=earlier.snap(e,f))
    files.write(HERE/f'INPUT_{i}.json',d)
    print(i,opening['bottled'],[earlier.paired.native_relic(r[1]) for r in d['after_bell']['offers'] if r[0]==2],flush=True)

if __name__=='__main__':
    for i in map(int,sys.argv[1:]):capture(i)
