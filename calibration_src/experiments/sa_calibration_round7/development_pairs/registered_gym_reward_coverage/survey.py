"""Find incompletely exposed actions on the matched full run and compare against retail at the same boundary."""
from collections import Counter
from pathlib import Path
import gzip
import json
from ..registered_discovery_repairs import campaign, edition
from ..natural_act_four import arena
from ...deep_state.natural import run as route

HERE = Path(__file__).resolve().parent
def run():
    plan = campaign.files.read(arena.HERE/'ACT4_FURTHEST.json')
    archive = arena.HERE/'original-inputs-991784430-uninterrupted.jsonl.raw.gz'
    with gzip.open(archive, 'rt') as stream:
        original = {r['step']: r['source'] for r in map(json.loads,stream)}
    engine = edition.make_engine()
    session = edition.make_session(engine)
    frame = session.reset(plan['seed'],ascension=20,final_act=True)
    partial = []
    for step, action in enumerate([*plan['actions'],None]):
        if frame.action_gaps or frame.policy_mask is None:
            native = original[step]; game = native['game_state']; screen = game['screen_state']
            holder = engine._inner.delegate._reward
            v = frame.state.vector
            partial.append(dict(step=step,floor=int(v[3]),page=frame.page,action=action,gaps=frame.action_gaps,
                holder=type(holder).__module__+'.'+type(holder).__name__,rights=[i for i,b in enumerate(frame.supported_actions) if b],
                holder_rights=getattr(holder,'_actions',{}),items=getattr(holder,'rows',None),belt=v[17:17+int(v[16])],
                relics=[r['id'] for r in game['relics']],original_page=game['screen_type'],
                original_rewards=[r['reward_type'] for r in screen.get('rewards',[])],
                original_cards=[c['id'] for c in screen.get('cards',[])],
                original_potions=[(p['id'],p['can_use'],p['can_discard']) for p in game['potions']],
                original_commands=native['available_commands']))
        if action is not None:
            frame=route.step(session,frame,action)
    assert frame.done and frame.state.vector[:5]==(31,66,74,56,4)
    result=dict(seed=plan['seed'],signature=edition.interface_signature().state_sha256,retail_archive_sha256=campaign.files.sha(archive),
                checked_boundaries=len(plan['actions'])+1,missing_boundaries=partial)
    campaign.files.write(HERE/'SURVEY.json',result)
    print(len(partial),Counter((r['page'],r['holder'].split('.')[-1]) for r in partial),flush=True)
if __name__=='__main__':run()
