"""Compose three observed event extensions while preserving their physical and original outcome checks."""
from types import SimpleNamespace
from . import omamori
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...match_inventory import session as matching
from ...combat_edges.campaign_stops import match as earlier_match
from ..augmenter import session as augmenter
from ...event_balances import session as balance
from ...event_results import session as event

_rid=event.relic_id
AUGMENT_RELICS={_rid(n) for n in ('PAPER_KRANE','OMAMORI','FUSION_HAMMER')}
MATCH_RELICS={_rid(n) for n in ('STRAWBERRY','THE_BOOT','BRONZE_SCALES')}
GOOP_RELICS={_rid(n) for n in ('ECTOPLASM','WHETSTONE','DREAM_CATCHER')}
augmenter_install=bind(augmenter.install,inspect=omamori.inspect,commit=omamori.commit,origin=bind(augmenter.origin,WITNESSED=augmenter.WITNESSED|AUGMENT_RELICS))
match_install=bind(matching.install,RELICS=matching.RELICS|earlier_match.RELICS|MATCH_RELICS)

def goop_result(offer,source,game,_previous_switch):
    v=offer.vector
    if (offer.name!='World of Goop' or offer.physical!=0 or v[0]<=11 or not balance.ECTO in dict(event.relics(v)) or
        not set(dict(event.relics(v)))<=GOOP_RELICS or tuple(v[2970:2979])!=(5,11,0,75,0,0,0,0,0)):return None
    def quoted(name,state):return (state[0]-11,state[1],state[2])
    receipt=bind(event.event_result,SLOTS={'World of Goop':(0,)},quoted_result=quoted)
    return receipt(offer.name,0,v,source.state.vector,game.seed)

def install(e):
    # The parent already orders acquired relics; do not attach its writer a second time.
    def retain_drop_receipt(function,**dependencies):
        if function is balance.leave.install:
            dependencies['GAPS']=dependencies['GAPS']|{'event_result_full_mask_unverified'}
        return bind(function,**dependencies)
    goop=bind(balance.install,settle=goop_result,order=SimpleNamespace(install=lambda engine:engine),_local_dependencies=retain_drop_receipt)
    return goop(match_install(augmenter_install(e)))
