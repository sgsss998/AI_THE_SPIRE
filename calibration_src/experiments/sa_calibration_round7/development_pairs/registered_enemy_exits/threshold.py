"""Check lethal first and second hits on an independent clone of the registered room."""
from tempfile import TemporaryDirectory
from . import source,session,original,edition

def run():
    job,old,_=source.register()[1114]
    e,s,f=source.replay(edition,job,old['actions'][:-1]);env=e._source._env
    copy=env.clone()
    with TemporaryDirectory() as d:
        control=session.build(d,source.HERE/'control.cpp','_registered_curl_control')
    control.select_hit_thresholds(env,copy)
    a=old['actions'][-1];input_id=next(r.simulator_id for r in e._raw.bindings if r.policy_id==a)
    expected=session.candidates(tuple(copy.observe()),a);assert [r[0] for r in expected]==[0,1]
    def physical():
        return [dict(hp=r['hp'],maximum=r['max'],block=r['block'],powers=r['powers'],targetable=r['targetable']) for r in session.battle.r3.ordinary.observer().inspect(copy)['rows']]
    evidence=source.campaign.read(source.HERE/'RETAIL_1114_threshold.json')
    def verify(position):
        rr=physical();native=evidence['rows'][position]['actors']
        for live,n in zip(rr,native):
            powers={k:v for k,v in n['powers'].items()}
            assert live['hp']==n['hp'] and live['maximum']==n['max'] and live['block']==n['block'] and live['targetable']!=n['gone']
            assert live['powers']=={ {'Curl Up':'CURL_UP','Weakened':'WEAK'}[k]:v for k,v in powers.items()}
        return rr
    stages=[verify(0)];unmodified=list(env.observe())
    assert not session.editor().restore_curl_on_dead(copy,expected)
    assert copy.is_valid(input_id) and copy.step(input_id)
    ghost=physical();assert [r['block'] for r in ghost]==[9,9,9]
    mutated=list(copy.observe());bad=list(expected);bad[1]=(*bad[1][:2],bad[1][2]+1,*bad[1][3:])
    assert not session.editor().restore_curl_on_dead(copy,bad) and list(copy.observe())==mutated
    assert session.editor().restore_curl_on_dead(copy,expected)
    assert not session.editor().restore_curl_on_dead(copy,expected)
    stages.append(verify(1))
    follow=original.FOLLOW[1114]
    f=source.step(s,f,a);binding=next(r.simulator_id for r in e._raw.bindings if r.policy_id==follow)
    assert copy.is_valid(binding) and copy.step(binding)
    stages.append(verify(2))
    assert unmodified[994]==13 and unmodified[1046]==11
    source.campaign.write(source.HERE/'THRESHOLD.json',dict(witness=source.campaign.sha(source.HERE/'RETAIL_1114_threshold.json'),mass_attack=a,
        next=follow,unmodified_hp=[int(unmodified[994]),int(unmodified[1046])],uncorrected=ghost,physical=stages,invalid_batch_atomic=True,
        duplicate_denied=True,origin_held_separate=True))
if __name__=='__main__':run()
