from tempfile import TemporaryDirectory
from pathlib import Path
import gzip,json
from ...gremlin_second_summon.position import build,HERE as RNG
from ...fixed_hand_bottles.session import reader
from .. import edition,source
HERE=Path(__file__).resolve().parent
def run():
    c,job=source.data();r=json.loads(gzip.decompress((source.HERE/'ROUTE.json.gz').read_bytes()))
    # The first registered post-discard split is captured once even when later candidate releases advance.
    control=r['actions'][:186];assert len(control)==186 and control[-1]==170
    e,s,f=source.replay(edition,job,control[:-1]);names=e._source._backend.CARD_IDS
    with TemporaryDirectory() as tmp:observe=build(tmp,RNG/'rng.cpp','_r7_leader_rng')
    snap=source.parent.old.snap(e,f);rng=observe.read(e._source._env)
    base=source.position()
    conv=lambda rows:[[names[c[0]-1],*c[1:]] for c in rows]
    cfg=dict(base,stats=snap['cash_hp'],vitals=snap['resources'][2:5],actor_rows=snap['raw_rows'],
             all_piles=[*(conv(pile) for pile in snap['piles'][:3]),conv(reader().exhaust(e._source._env))],
             powers=snap['rows']['rows'],player_flags=snap['player'],rng=rng,physical=snap['rows']['physical_order'],prefix=control)
    after=source.step(s,f,170);post=source.parent.old.snap(e,after)
    cfg['after_rng']=observe.read(e._source._env)
    cfg['expected']=dict(stats=post['cash_hp'],vitals=post['resources'][2:5],piles=[*(conv(x) for x in post['piles'][:3]),conv(reader().exhaust(e._source._env))],
                         orders=post['rows']['physical_order'],powers=post['rows']['rows'],raw_rows=post['raw_rows'])
    source.campaign.write(HERE/'INPUT.json',cfg);print(cfg['rng'],cfg['physical'],cfg['after_rng'],cfg['expected']['orders'],flush=True)
if __name__=='__main__':run()
