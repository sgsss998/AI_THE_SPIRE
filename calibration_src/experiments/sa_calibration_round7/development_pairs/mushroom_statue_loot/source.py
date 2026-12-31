"""Recover independent random streams on entering the event and just before the kill."""
from pathlib import Path
from tempfile import TemporaryDirectory
from ..forge_with_ornithopter import edition as parent
from ..joint_reward_stops import source as archive
from ..following_combat.capture import replay,step,legal
from ... import campaign
from ...combat_rewards.ambush import EVENT
from ...development_rewards.extra import session as previous
from ...death_family.thief_rewards.observation.build import build
from ...development_rewards.encounters import session as actors
from ...event_results import session as game
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.ordinary_reward_hooks193.audit import RETAIL

HERE=Path(__file__).resolve().parent
CASE=archive.HERE/'CASE_804.json'
def run():
    case=campaign.read(CASE); job=case['job']; route=case['actions']
    with TemporaryDirectory() as temp:probe=build(temp,HERE/'inspector.cpp','_r7_fungi_source')
    e,s,f=replay(parent,job,[]);facts=[]
    def native():
        raw=probe.state(e._source._env)
        for key in ('misc','card','potion'):
            raw[key]=[int(w)%(1<<64) if i<2 else int(w) for i,w in enumerate(raw[key])]
        return raw
    for i,a in enumerate(route):
        v=f.state.vector
        if int(v[3])==13 and (v[9]==EVENT or 'MUSHROOM' in f.page or i==len(route)-1):
            facts.append(dict(index=i,page=f.page,action=a,room=v[3:10],streams=native()))
        f=step(s,f,a)
    assert not legal(f) and f.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==case['packet']
    owner=e._inner.delegate;mods=previous.later;held=set(dict(game.relics(f.state.vector)))
    try:previous.Mushroom(owner._provider,owner._delegate)
    except Unsupported as exc: reason=str(exc)
    else:reason=None
    goods=[['CARD',e._source._backend.CARD_IDS[r[1]-1],r[2]] if r[0]==1 else r for r in case['rows']]
    physical=actors.enemy_receipt(e._source._env,f.engine_steps)
    report=dict(case_digest=campaign.sha(CASE),job=job,steps=len(route),before=facts,after=native(),
        before_room=case['before'],after_room=case['after'],goods=goods,physical=physical,excluded=list(held-mods.KNOWN),
        exception=list(held&mods.SCOPE_EXCEPTIONS),previous_error=reason,version=parent.interface_signature().state_sha256)
    print('case',len(route),'sources',[(r['index'],r['page']) for r in facts],'after',report['after'],'goods',goods,'error',reason,flush=True)
    campaign.write(HERE/'SOURCE.json',report)
if __name__=='__main__':run()
