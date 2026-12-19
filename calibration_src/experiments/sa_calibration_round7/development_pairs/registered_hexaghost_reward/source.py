"""Recover the real inputs to reward generation from the registered pre-victory turn."""
from pathlib import Path
from tempfile import TemporaryDirectory

from ... import campaign
from ...death_family.thief_rewards.observation.build import build
from ..following_combat.capture import replay, step
from ..registered_looter_bowl import capture as loot
from ..registered_unified_candidate import edition

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'registered_boss_reward_followup' / 'CASE_1504.json'


def capture():
    if campaign.sha(OLD) != '8b3b125f4313189ca517c41de9127f30613d872bd72008a8586ed4b00cf415fe':
        raise ValueError('Old source record changed')
    old = campaign.read(OLD)
    job, actions = old['job'], old['actions']
    engine, session, before = replay(edition, job, actions[:-1])
    pre = loot.rng(engine)
    with TemporaryDirectory() as temp:
        reader = build(temp, HERE / 'streams.cpp', '_r7_live_boss_loot_streams')
    live_pre = reader.read(engine._source._env, True)
    raw = engine._raw.raw_base
    kinds = engine._source._backend.CARD_IDS
    record = dict(job=job, stats=list(raw[:26]), held=[
        [loot.relic_class(loot.REL[k]), n] for k, n in loot.relics(raw)],
        belt=[loot.POTIONS.get(k) for k in raw[17:17+int(raw[16])]],
        deck=[[kinds[k-1], u] for k, u in loot.deck(raw)], streams=pre,
        original_source=campaign.sha(OLD), signature=edition.interface_signature().state_sha256)
    after = step(session, before, actions[-1])
    post = loot.rng(engine)
    live_post = reader.read(engine._source._env, False)
    if (after.page != 'REWARD_UNVERIFIED' or list(after.action_gaps) != old['gaps']
            or pre != old['pre_rng'] or post != old['post_rng']):
        raise ValueError('Reward boundary or random streams changed')
    record.update(post_streams=post, rows=old['rows'], public_steps=len(actions),
                  public_action=actions[-1])
    record.update(stored_at_pre_kill=pre, streams=live_pre, post_streams=live_post)
    campaign.write(HERE / 'LIVE_SOURCE.json', record)
    return record


if __name__ == '__main__':
    capture()
