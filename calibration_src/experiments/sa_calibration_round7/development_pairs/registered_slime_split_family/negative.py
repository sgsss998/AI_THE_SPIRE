"""Replay the same end-turn on two independent physical states straddling the actual split threshold."""
from dataclasses import replace
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from ..following_combat.capture import replay,step
from ..registered_boss_threshold.observer import reader
from . import source,session,edition

def run():
    job,old=source.registration(source.FOLDER/'5442.json.gz')
    e,s,f=replay(edition,job,old['actions'][:-1])
    observation=reader().current(e._source._env)
    with TemporaryDirectory() as folder:
        control=build(folder,source.HERE/'control.cpp','_observed_split_control')
    above=e._source._env.clone()
    control.set_control_hp(e._source._env,above,81)
    assert above.is_valid(80) and above.step(80)
    after=step(s,f,170)
    assert session.birth(f,after,170,observation,False)
    for x in (f,after):assert not edition.checks.audit_frame(x)
    bad=list(f.state.vector);bad[994]=81
    changed=replace(f,state=replace(f.state,vector=tuple(bad)))
    high=(observation[0],observation[1],81,*observation[3:])
    assert not session.birth(changed,after,170,high,False)
    assert not session.birth(f,after,169,observation,False)
    raw=session.battle.r3.ordinary.observer().inspect(above)
    native=source.campaign.files.read(source.HERE/'menus/RETAIL_5442_above.json')['rows'][1]
    original=source.campaign.files.read(source.HERE/'menus/RETAIL_5442.json')['rows'][1]
    assert [(r['id'],r['hp'],r['max']) for r in raw['rows']]==[('SLIME_BOSS',76,150)]
    assert [(r['id'],r['hp'],r['maximum']) for r in native['actors']]==[('SlimeBoss',76,150)]
    assert [r['hp'] for r in original['actors']]==[73,0,73] and after.state.vector[994]==after.state.vector[1098]==73
    report=dict(signature=edition.interface_signature().state_sha256,index=5442,poison=5,matched_control=dict(before_hp=81,after_hp=76,split=False),
                matched_case=dict(before_hp=78,child_hp=73,split=True),wrong_action_rejected=True,wrong_threshold_rejected=True,
                input_archives=[source.campaign.files.sha(source.HERE/'menus'/name) for name in ('RETAIL_5442.json','RETAIL_5442_above.json')])
    source.campaign.files.write(source.HERE/'NEGATIVE.json',report)
    print(report,flush=True)

if __name__=='__main__':
    run()
