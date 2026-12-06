"""Act II ordinary rewards for Ectoplasm, Snake Skull and the three relics from Calling Bell."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..bowl_doll_followups import session as prior
from ...development_rewards.encounters.session import enemy_receipt

PARTY=frozenset(prior.relic_id(k) for k in ('ECTOPLASM','SNECKO_SKULL','CALLING_BELL','TINY_CHEST','SINGING_BOWL','INCENSE_BURNER'))
ENERGY=next(k for k,name in prior.POTIONS.items() if name=='Energy Potion')


def inventory(v):
    return (v[4:6]==(2,20) and int(v[23])==len(PARTY) and prior.held(v)==PARTY and v[16]==2 and
            all(x in (0,ENERGY) for x in v[17:19]) and sum(bool(x) for x in v[17:19])<=1)


cleared=bind(prior.combat.ended,inventory=inventory)


class EnergyBowl(prior.BlockedBowl):
    step=bind(prior.BlockedBowl.step,bowl_inventory=inventory)


def install(e):
    if getattr(e,'_city_bell_ectoplasm',False):return e
    owner=e._inner.delegate;old=owner._capture
    def capture(source):
        before=owner._prior;f=old(source)
        if f.page!='REWARD_UNVERIFIED' or owner._reward is not None or not cleared(before,source):return f
        ended=enemy_receipt(e._source._env,source.engine_steps)
        if (len(ended)!=1 or ended[0]['id']!='SHELLED_PARASITE' or ended[0]['hp']!=0 or
                any(ended[0][k] for k in ('escaping','will_escape','half_dead','targetable'))):return f
        try:
            award=EnergyBowl(owner._provider,owner._delegate)
        except Unsupported:return f
        kinds=[r[0] for r in award.rows]
        if (kinds!=[4,1,1,1,3,6,14] or award.rows[4][1]!=ENERGY or not 10<=award.rows[0][1]<=20
                or any(award.p.base[17:19])):return f
        owner._reward=award
        return old(source)
    owner._capture=capture;e._city_bell_ectoplasm=True
    return e


check_menu=bind(prior.project,BlockedBowl=EnergyBowl,bowl_inventory=inventory)


def project(frame,engine):
    return check_menu(frame,engine) if type(engine._inner.delegate._reward) is EnergyBowl else frame
