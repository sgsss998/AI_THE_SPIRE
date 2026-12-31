from . import arena,branches
from .collector_purse import edition
from ...episode import option_row
from ...deep_state.endgame_search.compact import RELIC
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from types import SimpleNamespace
import json,sys
def policy():
    prior=branches.selector()
    rank=('FUSION_HAMMER','COFFEE_DRIPPER','CURSED_KEY','RUNIC_PYRAMID','SOZU','VELVET_CHOKER','SLAVERS_COLLAR','HOVERING_KITE','SNECKO_EYE','BUSTED_CROWN','PHILOSOPHERS_STONE','ECTOPLASM')
    def choose(f,legal):
        v=f.state.vector
        if f.page=='BOSS_CHEST_ROOM' and 110 in legal:return 110
        if f.page=='BOSS_RELIC_PICKER':
            rows=[(RELIC.get(r[1]),a) for a in legal if (r:=option_row(v,a)) and r[0]==2]
            return min(rows,key=lambda t:rank.index(t[0]) if t[0] in rank else len(rank))[1] if rows else prior(f,legal)
        return prior(f,legal)
    return choose
def run():
    seed,label,file,step=sys.argv[1:5];r=json.loads((arena.HERE/file).read_bytes());prefix=r['actions'][:int(step)]
    if len(sys.argv)>5:prefix+=list(map(int,sys.argv[5:]))
    follow=bind(arena.run,edition=edition,conserve=SimpleNamespace(Search=arena.conserve.Search,chooser=policy))
    follow(int(seed),label,prefix)
if __name__=='__main__':run()
