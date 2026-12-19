"""Recover the exact simulator prefix and physical starting rewards from the 704-seed registration."""
import gzip
import json
from pathlib import Path
from ... import campaign
from ..following_combat.capture import replay, step

HERE = Path(__file__).resolve().parent
SEED = 9000035
ARCHIVE = HERE.parents[1] / 'regression' / '1c5deeb2fa6bbd11649a8a28dbb123c30e324e65dd96b1f09e80361607a075e5'

def source():
    case = next(c for c in campaign.read(ARCHIVE / 'PHYSICAL_PARTIAL_MENUS.json')['cases'] if c['seed'] == SEED)
    with gzip.open(ARCHIVE / 'games.jsonl.gz', 'rt') as stream:
        game = next(row for line in stream if (row := json.loads(line))['seed'] == SEED)
    spec = case['job']
    assert game['trace_sha256'] == case['trace']
    return case, game, dict(seed=SEED, process_rng={k:spec[k] for k in ('initial_words','shop_pitch')})

def at(edition,index):
    _,game,job = source()
    return replay(edition,job,game['actions'][:index])

if __name__ == '__main__':
    from ... import campfire_event_and_nightmare as edition
    e,s,f=at(edition,88)
    _,game,_=source()
    for idx,a in enumerate(game['actions'][88:160],88):
        if idx in (88,89,90,91,155,156,157,158,159):
            owner=e._inner.delegate._reward
            print(idx,f.page,type(owner).__module__,type(owner).__name__,list(f.action_gaps),getattr(owner,'_actions',None),flush=True)
        f=step(s,f,a)
