"""A test policy with Sozu leaves unpurchasable potions on the shelf. Real player clicks stay available."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import episode
from ..deep_state.natural import run,public_deep,opening_portfolio,supply_policy
from ..deep_state.endgame_search import early_keys,late_policy
from ..acceptance import paired_runner,planner_receipt,late_runner
from ..deep_state.reptomancer_runner import episode as battle
from ..late_shops import session as store

def shop(frame,legal,flavor,visited):
    v=frame.state.vector
    if frame.page=='SHOP_SCREEN' and store.stock.SOZU in v[32:112:2]:
        legal=[a for a in legal if (episode.option_row(v,a) or (None,))[0]!=3]
    return supply_policy.choose(frame,legal,flavor,visited)

follow=bind(run.follow,supply_policy=SimpleNamespace(choose=shop))
opening=bind(opening_portfolio.game,follow=follow)
deep=SimpleNamespace(POLICIES=public_deep.POLICIES,game=bind(public_deep.game,follow=follow))
late=bind(late_policy.game,opening=opening,follow=follow)
early_late=bind(late,prefer=early_keys.prefer)
early=bind(early_keys.game,late=early_late)

def late_replay(seed,strategy,cap,module,checks):
    if strategy==paired_runner.EARLY:
        def game(seed,*,edition,cap,verify,collect_keys):
            return early(seed,edition,cap,verify)
        runtime=SimpleNamespace(LATE=(paired_runner.EARLY,),FailedAttempt=late_runner.FailedAttempt,late_policy=SimpleNamespace(game=game))
    else:
        runtime=SimpleNamespace(LATE=late_runner.LATE,FailedAttempt=late_runner.FailedAttempt,late_policy=SimpleNamespace(game=late))
    return bind(planner_receipt.replay,episode=battle.proxy,late_runner=runtime,public_deep=deep)(seed,strategy,cap,module,checks)
