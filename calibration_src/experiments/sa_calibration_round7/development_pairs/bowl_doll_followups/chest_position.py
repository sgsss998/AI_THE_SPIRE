from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import core_pools
from ...death_family.thief_rewards.observation.build import build
from ...opening_edges.shrine.session import observer
from ...deep_events.wheel_relics.session import words
from . import source
def run():
    case=source.retained(7039);e,s,f=source.replay(source.parent,case['job'],case['actions'][:-1]);env=e._source._env
    with TemporaryDirectory() as tmp:info=build(tmp,source.HERE/'inspector.cpp','_r7_last_doll_chest').chest(env)
    def snap():
        n=observer().audit(env);ids=core_pools()[0]
        return dict(pools={k:[ids[source.REL[v]] for v in n[k]] for k in ('common','uncommon','rare')},
                    relic=list(words(n['all_rng'][11])),treasure=list(words(n['all_rng'][13])))
    before=snap();g=source.step(s,f,case['actions'][-1]);after=snap()
    result=dict(size=['SmallChest','MediumChest','LargeChest'][info[0]],tier=['COMMON','UNCOMMON','RARE'][info[1]],
                has_gold=bool(info[2]),before=before,after=after,opened=source.campaign.sha(source.HERE/'CASE_7039.json'))
    source.campaign.write(source.HERE/'CHEST_POSITION.json',result)
    print(info,[before['pools'][k][0] for k in ('common','uncommon','rare')],flush=True)
if __name__=='__main__':run()
