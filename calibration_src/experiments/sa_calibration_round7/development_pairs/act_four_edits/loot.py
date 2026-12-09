"""Read the first post-elite page before either side opens or takes any reward."""
import json,gzip
from . import paired,retail_profile as edition
from ...episode import option_row
from ...deep_state.historical_routes.current.first import CARD,RELIC
from types import SimpleNamespace
def run():
    with gzip.open(paired.HERE/'shield-left-retail.json.gz','rt') as rd:raw=json.load(rd)
    g=raw['conditions'];e,s,f=paired.prepared(SimpleNamespace(make_engine=lambda:edition.make_engine(original_sources=[]),make_session=edition.make_session),g['seed'],lambda core:paired.setup().prepare(core,False,g['hp'],False))
    f=paired.sim.step(s,f,110)
    for row in raw['rows'][:-1]:f=paired.sim.step(s,f,paired.action(row['command']))
    original=raw['rows'][-1]['snapshot']['game_state']['screen_state']['rewards']
    avail=[i for i,yes in enumerate(f.supported_actions) if yes]
    values={i:list(option_row(f.state.vector,i)) for i in avail if 110<=i<170}
    print(available:=dict(page=f.page,legal=avail,source=original,slots=values,model_relic=RELIC[values[111][1]],view=f.state.vector[6:10]),flush=True)
    paired.campaign.write(paired.HERE/'ELITE_REWARD.json',available)
if __name__=='__main__':run()
